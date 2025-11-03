import pandas as pd
import numpy as np
import praw 
import json
import re
from datetime import datetime
import matplotlib.pyplot as plt
import seaborn as sns
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
import logging
from typing import List, Dict, Any, Optional
import time
from scipy.stats import entropy as scipy_entropy

# Configuração de logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Download de recursos do NLTK (executar apenas na primeira vez)
try:
    nltk.download('vader_lexicon', quiet=True)
except:
    logger.warning("Não foi possível baixar recursos do NLTK")

# Chaves da API 
try:
    # CLIENT_ID e CLIENT_SECRET
    reddit = praw.Reddit(
        client_id="cPcl1c0DgWZUXBekpmPAxw",
        client_secret="ptfKKHYBe9n5DQRyPPy2AGMmXWrj1g",
        user_agent="nexpol"
    )
    logger.info("Conexão com a API do Reddit estabelecida com sucesso usando PRAW.")
except Exception as e:
    logger.error(f"Erro na conexão com a API do Reddit: {e}")
    reddit = None

class RedditDataProcessor:
    def __init__(self):
        self.sia = SentimentIntensityAnalyzer()
        self.processed_data = pd.DataFrame()
    
    def fetch_reddit_data(self, subreddit: str, limit: int = 100, comment_limit: int = 20) -> Optional[pd.DataFrame]:
        # Busca dados do Reddit usando a biblioteca PRAW para autenticação
        if not reddit:
            logger.error("Objeto Reddit não inicializado. Não é possível buscar dados.")
            return None
        
        try:
            logger.info(f"Buscando posts e comentários de r/{subreddit}...")
            processed_posts = []
            
            # Pega os posts do subreddit
            for submission in reddit.subreddit(subreddit).hot(limit=limit):
                # Coletar comentários do post
                comments_data = self._fetch_post_comments(submission, comment_limit)
                
                processed_posts.append({
                    'id': submission.id,
                    'title': submission.title,
                    'author': submission.author.name if submission.author else '[deleted]',
                    'score': submission.score,
                    'upvote_ratio': submission.upvote_ratio,
                    'num_comments': submission.num_comments,
                    'created_utc': datetime.fromtimestamp(submission.created_utc),
                    'url': submission.url,
                    'selftext': submission.selftext if submission.selftext else '',
                    'subreddit': submission.subreddit.display_name,
                    'comments': comments_data,  # Lista de comentários
                    'comments_count': len(comments_data)  # Quantidade de comentários coletados
                })
            
            logger.info(f"Coletados {len(processed_posts)} posts com comentários de r/{subreddit}")
            return pd.DataFrame(processed_posts)
            
        except Exception as e:
            logger.error(f"Erro ao buscar posts de r/{subreddit}: {e}")
            return None

    def _fetch_post_comments(self, submission, comment_limit: int = 20) -> List[Dict]:
        """Extrai comentários de um post específico"""
        comments = []
        try:
            # Configurar para expandir comentários (remover MoreComments)
            submission.comments.replace_more(limit=0)
            
            # Coletar comentários principais (top-level)
            comment_counter = 0
            for comment in submission.comments:
                if comment_limit and comment_counter >= comment_limit:
                    break
                    
                try:
                    comment_data = {
                        'comment_id': comment.id,
                        'comment_author': comment.author.name if comment.author else '[deleted]',
                        'comment_body': comment.body,
                        'comment_score': comment.score,
                        'comment_created_utc': datetime.fromtimestamp(comment.created_utc),
                        'comment_permalink': comment.permalink,
                        'is_submitter': comment.is_submitter,
                        'depth': 0  # Comentário de nível principal
                    }
                    comments.append(comment_data)
                    comment_counter += 1
                    
                    # Coletar respostas aos comentários (até 5 respostas por comentário)
                    reply_counter = 0
                    for reply in comment.replies:
                        if reply_counter >= 5:  # Limite de respostas por comentário
                            break
                        try:
                            reply_data = {
                                'comment_id': reply.id,
                                'comment_author': reply.author.name if reply.author else '[deleted]',
                                'comment_body': reply.body,
                                'comment_score': reply.score,
                                'comment_created_utc': datetime.fromtimestamp(reply.created_utc),
                                'comment_permalink': reply.permalink,
                                'is_submitter': reply.is_submitter,
                                'depth': 1,  # Resposta de primeiro nível
                                'parent_comment_id': comment.id
                            }
                            comments.append(reply_data)
                            reply_counter += 1
                            comment_counter += 1
                            
                            if comment_limit and comment_counter >= comment_limit:
                                break
                                
                        except Exception as e:
                            logger.warning(f"Erro ao processar resposta: {e}")
                            continue
                            
                except Exception as e:
                    logger.warning(f"Erro ao processar comentário {comment.id}: {e}")
                    continue
            
            logger.debug(f"Coletados {len(comments)} comentários para o post {submission.id}")
            
        except Exception as e:
            logger.error(f"Erro ao extrair comentários do post {submission.id}: {e}")
        
        return comments

    def analyze_comments_sentiment(self, comments: List[Dict]) -> List[Dict]:
        """Analisa sentimento de uma lista de comentários"""
        sentiment_results = []
        for comment in comments:
            sentiment = self.analyze_sentiment(comment['comment_body'])
            sentiment_results.append({
                'comment_id': comment['comment_id'],
                'sentiment': sentiment,
                'text_preview': comment['comment_body'][:100] + '...' if len(comment['comment_body']) > 100 else comment['comment_body']
            })
        return sentiment_results

    def clean_text(self, text: str) -> str:
        # Limpa o texto preservando elementos importantes para análise de sentimento
        if not isinstance(text, str):
            return ""
        
        text = re.sub(r'http\S+', '', text) # Remove apenas URLs
        text = re.sub(r'[\[\]{}()<>]', '', text)  # Remove apenas alguns caracteres especiais
        text = re.sub(r'\s+', ' ', text) # Normaliza espaços e quebras de linha
        
        return text.strip()
    
    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        # Analisa sentimento do texto usando VADER com texto original
        try:
            # Usa texto limpo mas não excessivamente
            cleaned_text = self.clean_text(text)
            
            # Reduz limite mínimo de palavras
            if not cleaned_text or len(cleaned_text.split()) < 2:
                return {'compound': 0, 'pos': 0, 'neg': 0, 'neu': 0}
            
            # Analisa com VADER - ele lida bem com pontuação e maiúsculas
            scores = self.sia.polarity_scores(cleaned_text)
            return scores
            
        except Exception as e:
            logger.error(f"Erro na análise de sentimento: {e}")
            return {'compound': 0, 'pos': 0, 'neg': 0, 'neu': 0}
    
    def calculate_polarization_score(self, sentiment_scores: List[Dict]) -> float:
        # Calcula score de polarização baseado na variância dos sentimentos
        try:
            compounds = [score['compound'] for score in sentiment_scores]
            if not compounds:
                return 0
            
            polarization = np.var(compounds)  # Variância como medida de polarização
            return float(polarization)
            
        except Exception as e:
            logger.error(f"Erro no cálculo de polarização: {e}")
            return 0

    def calculate_advanced_polarization(self, sentiment_scores: List[Dict]) -> Dict[str, Any]:
        """Calcula polarização avançada com múltiplas métricas"""
        try:
            compounds = [score['compound'] for score in sentiment_scores]
            if not compounds:
                return {
                    'final_score': 0,
                    'level': 'very_low',  # Retorna chave em vez de texto
                    'components': {},
                    'category': 'neutral',
                    'raw_variance': 0
                }
            
            # Métricas de polarização
            raw_variance = np.var(compounds)
            
            # Extremismo (proporção de sentimentos extremos)
            extreme_positive = len([c for c in compounds if c > 0.5])
            extreme_negative = len([c for c in compounds if c < -0.5])
            extremism = (extreme_positive + extreme_negative) / len(compounds) if compounds else 0
            
            # Entropia da distribuição
            hist, _ = np.histogram(compounds, bins=5, range=(-1, 1))
            hist = hist[hist > 0]  # Remove bins vazios
            if len(hist) > 1:
                entropy = scipy_entropy(hist)
                normalized_entropy = entropy / np.log(len(hist))
            else:
                normalized_entropy = 0
            
            # Coeficiente de Gini (desigualdade)
            sorted_compounds = np.sort(np.abs(compounds))
            n = len(sorted_compounds)
            if n > 0 and np.sum(sorted_compounds) > 0:
                gini = (2 * np.sum(np.arange(1, n+1) * sorted_compounds)) / (n * np.sum(sorted_compounds)) - (n + 1) / n
                gini = max(0, gini)
            else:
                gini = 0
            
            # Score final combinado
            final_score = (raw_variance * 0.4 + extremism * 0.3 + 
                         (1 - normalized_entropy) * 0.2 + gini * 0.1)
            
            # Definir nível baseado no score
            if final_score <= 0.02:
                level_key = 'very_low'
                category = 'neutral'
            elif final_score <= 0.04:
                level_key = 'low'
                category = 'balanced'
            elif final_score <= 0.07:
                level_key = 'moderate'
                category = 'moderate'
            elif final_score <= 0.1:
                level_key = 'high'
                category = 'polarized'
            else:
                level_key = 'very_high'
                category = 'highly_polarized'
            
            return {
                'final_score': final_score,
                'level': level_key,  # Retorna chave em vez de texto
                'components': {
                    'variance': raw_variance,
                    'extremism': extremism,
                    'entropy': normalized_entropy,
                    'gini': gini
                },
                'category': category,
                'raw_variance': raw_variance
            }
            
        except Exception as e:
            logger.error(f"Erro no cálculo avançado de polarização: {e}")
            return {
                'final_score': 0,
                'level': 'very_low',
                'components': {},
                'category': 'neutral',
                'raw_variance': 0
            }
    
    def process_data(self, subreddit: str, sample_size: int = 50, comment_limit: int = 20) -> bool:
        # Processa dados do Reddit e calcula métricas de polarização
        try:
            logger.info(f"Iniciando processamento para r/{subreddit}")
            
            # Buscar dados com comentários
            df = self.fetch_reddit_data(subreddit, sample_size, comment_limit)
            if df is None or df.empty:
                logger.warning("Nenhum dado encontrado ou erro na busca")
                return False
            
            # Análise de sentimento nos posts
            logger.info("Realizando análise de sentimento nos posts...")
            df['sentiment_scores'] = df['title'].apply(
                lambda x: self.analyze_sentiment(str(x))
            )
            
            # Extrair métricas de sentimento dos posts
            df['sentiment_compound'] = df['sentiment_scores'].apply(lambda x: x['compound'])
            df['sentiment_positive'] = df['sentiment_scores'].apply(lambda x: x['pos'])
            df['sentiment_negative'] = df['sentiment_scores'].apply(lambda x: x['neg'])
            df['sentiment_neutral'] = df['sentiment_scores'].apply(lambda x: x['neu'])

            # Análise de sentimento nos comentários
            logger.info("Realizando análise de sentimento nos comentários...")
            all_comments_sentiments = []
            total_comments_collected = 0
            
            for _, post in df.iterrows():
                if post['comments']:
                    comment_sentiments = self.analyze_comments_sentiment(post['comments'])
                    all_comments_sentiments.extend([sentiment['sentiment'] for sentiment in comment_sentiments])
                    total_comments_collected += len(post['comments'])
            
            # Combinar sentimentos de posts e comentários para análise de polarização
            all_sentiments = df['sentiment_scores'].tolist() + all_comments_sentiments
            
            polarization_result = self.calculate_advanced_polarization(all_sentiments)
            logger.info(f"Score de polarização avançado (posts + comentários): {polarization_result['final_score']:.4f}")
            
            # Estatísticas básicas
            stats = {
                'subreddit': subreddit,
                'total_posts': len(df),
                'total_comments_analyzed': total_comments_collected,
                'avg_score': df['score'].mean(),
                'avg_comments': df['num_comments'].mean(),
                'avg_comments_collected': total_comments_collected / len(df) if len(df) > 0 else 0,
                'polarization_score': polarization_result['final_score'], 
                'polarization_level': polarization_result['level'],       
                'polarization_components': polarization_result['components'],  
                'subreddit_category': polarization_result['category'],   
                'raw_polarization_variance': polarization_result['raw_variance'],  
                'avg_sentiment': df['sentiment_compound'].mean(),
                'avg_comment_sentiment': np.mean([s['compound'] for s in all_comments_sentiments]) if all_comments_sentiments else 0,
                'positive_posts': len(df[df['sentiment_compound'] > 0.05]),
                'negative_posts': len(df[df['sentiment_compound'] < -0.05]),
                'neutral_posts': len(df[(df['sentiment_compound'] >= -0.05) & (df['sentiment_compound'] <= 0.05)]),
                'comments_data': all_comments_sentiments
            }
            
            self.processed_data = df
            self.stats = stats
            
            logger.info("Processamento concluído com sucesso")
            return True
            
        except Exception as e:
            logger.error(f"Erro no processamento: {e}")
            return False
    
    def generate_report(self, output_file: str = "polarization_report.txt"):
        # Gera relatório da análise
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("=" * 60 + "\n")
                f.write("RELATÓRIO DE ANÁLISE DE POLARIZAÇÃO - NEXPOL\n")
                f.write("=" * 60 + "\n\n")
                
                f.write(f"Subreddit analisado: r/{self.stats['subreddit']}\n")
                f.write(f"Categoria detectada: {self.stats['subreddit_category']}\n")
                f.write(f"Total de posts analisados: {self.stats['total_posts']}\n")
                f.write(f"Total de comentários analisados: {self.stats['total_comments_analyzed']}\n")
                f.write(f"Score médio dos posts: {self.stats['avg_score']:.2f}\n")
                f.write(f"Comentários médios por post: {self.stats['avg_comments']:.2f}\n")
                f.write(f"Comentários coletados por post: {self.stats['avg_comments_collected']:.2f}\n\n")

                f.write("ANÁLISE AVANÇADA DE POLARIZAÇÃO (POSTS + COMENTÁRIOS):\n")
                f.write(f"Score Final: {self.stats['polarization_score']:.4f}\n")
                f.write(f"Nível: {self.stats['polarization_level']}\n")
                
                components = self.stats.get('polarization_components', {})
                if components:
                    f.write("\nCOMPONENTES DA POLARIZAÇÃO:\n")
                    f.write(f"• Dispersão Geral (Variância): {components.get('variance', 0):.4f}\n")
                    f.write(f"• Extremismo: {components.get('extremism', 0):.4f}\n")
                    f.write(f"• Concentração (Entropia): {components.get('entropy', 0):.4f}\n")
                    f.write(f"• Desigualdade (Gini): {components.get('gini', 0):.4f}\n")
                
                f.write("\nDISTRIBUIÇÃO DE SENTIMENTOS:\n")
                f.write(f"Posts positivos: {self.stats['positive_posts']} ({self.stats['positive_posts']/self.stats['total_posts']*100:.1f}%)\n")
                f.write(f"Posts neutros: {self.stats['neutral_posts']} ({self.stats['neutral_posts']/self.stats['total_posts']*100:.1f}%)\n")
                f.write(f"Posts negativos: {self.stats['negative_posts']} ({self.stats['negative_posts']/self.stats['total_posts']*100:.1f}%)\n")
                f.write(f"Sentimento médio dos posts: {self.stats['avg_sentiment']:.4f}\n")
                f.write(f"Sentimento médio dos comentários: {self.stats['avg_comment_sentiment']:.4f}\n")
                
                # Top posts mais polarizados
                polarized_posts = self.processed_data.nlargest(5, 'sentiment_compound')
                f.write("\nTOP POSTS MAIS POSITIVOS:\n")
                for idx, row in polarized_posts.iterrows():
                    f.write(f"- {row['title'][:50]}... (Score: {row['score']}, Sentimento: {row['sentiment_compound']:.4f}, Comentários: {row['comments_count']})\n")
                
                polarized_posts = self.processed_data.nsmallest(5, 'sentiment_compound')
                f.write("\nTOP POSTS MAIS NEGATIVOS:\n")
                for idx, row in polarized_posts.iterrows():
                    f.write(f"- {row['title'][:50]}... (Score: {row['score']}, Sentimento: {row['sentiment_compound']:.4f}, Comentários: {row['comments_count']})\n")
            
            logger.info(f"Relatório salvo em {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"Erro na geração do relatório: {e}")
            return False

    def generate_visualizations(self):
        # Gera visualizações básicas dos sentimentos dos posts
        try:
            if self.processed_data is None or self.processed_data.empty:
                logger.warning("Nenhum dado processado para visualização.")
                return

            # Gráfico 1: Distribuição de sentimentos dos posts
            plt.figure(figsize=(12, 5))
            
            plt.subplot(1, 2, 1)
            sns.histplot(self.processed_data['sentiment_compound'], bins=20, kde=True)
            plt.title('Distribuição dos Sentimentos dos Posts')
            plt.xlabel('Sentimento (Compound)')
            plt.ylabel('Frequência')
            
            # Gráfico 2: Score vs. Sentimento
            plt.subplot(1, 2, 2)
            sns.scatterplot(x='score', y='sentiment_compound', data=self.processed_data, hue='comments_count')
            plt.title('Score vs. Sentimento (tamanho por comentários)')
            plt.xlabel('Score')
            plt.ylabel('Sentimento (Compound)')
            
            plt.tight_layout()
            plt.savefig('sentiment_analysis.png')
            plt.close()
            logger.info("Visualizações salvas como 'sentiment_analysis.png'.")

        except Exception as e:
            logger.error(f"Erro ao gerar visualizações: {e}")

if __name__ == "__main__":
    # Executar teste específico de sentimentos
    processor = RedditDataProcessor()
    
    # Analisar subreddits políticos comuns para comparação
    subreddits = ["politics", "news", "Conservative"]  # Adicione subreddits para testar
    
    for subreddit in subreddits:
        print(f"\nAnalisando r/{subreddit}...")
        
        success = processor.process_data(subreddit, sample_size=10, comment_limit=15)
        if success:
            # Gerar visualizações
            processor.generate_visualizations()
            
            # Gerar relatório
            report_file = f"report_{subreddit}.txt"
            processor.generate_report(report_file)
            
            print(f"Análise de r/{subreddit} concluída. Relatório: {report_file}")
            
            # Mostrar estatísticas de sentimentos
            print(f"Posts analisados: {processor.stats['total_posts']}")
            print(f"Comentários analisados: {processor.stats['total_comments_analyzed']}")
            print(f"Sentimento médio dos posts: {processor.stats['avg_sentiment']:.4f}")
            print(f"Sentimento médio dos comentários: {processor.stats['avg_comment_sentiment']:.4f}")
            print(f"Score de polarização: {processor.stats['polarization_score']:.4f}")
        else:
            print(f"Falha na análise de r/{subreddit}")
        
        # Esperar entre requisições para não sobrecarregar a API
        time.sleep(2)