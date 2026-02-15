import type { NewsArticle } from '../types';
import './NewsCard.css';

interface NewsCardProps {
  article: NewsArticle;
}

function timeAgo(dateStr: string): string {
  try {
    const date = new Date(dateStr);
    const diff = Date.now() - date.getTime();
    const hours = Math.floor(diff / 3600000);
    if (hours < 1) return 'Just now';
    if (hours < 24) return `${hours}h ago`;
    return `${Math.floor(hours / 24)}d ago`;
  } catch {
    return '';
  }
}

export default function NewsCard({ article }: NewsCardProps) {
  return (
    <a
      href={article.link || '#'}
      target="_blank"
      rel="noopener noreferrer"
      className="news-card"
    >
      <div className="news-meta">
        <span className="news-source">{article.source}</span>
        <span className="news-time">{timeAgo(article.published_at)}</span>
      </div>
      <h4 className="news-headline">{article.headline}</h4>
      {article.description && (
        <p className="news-desc">{article.description}</p>
      )}
    </a>
  );
}
