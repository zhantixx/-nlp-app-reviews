(() => {
  const cardSelectors = [
    '[data-review-id]', '[data-testid="review"]', '[data-testid="review-card"]',
    '[itemprop="review"]', '.RHo1pe', '.we-customer-review',
    '.review-card', '.review-item', '.user-review', 'article.review',
  ];
  const bodySelectors = [
    '[itemprop="reviewBody"]', '[data-testid="review-body"]',
    '.h3YV2d', '.we-customer-review__body', '.review-body',
    '.review-text', '.review-content', '.content',
  ];
  const cards = [...new Set(cardSelectors.flatMap(selector =>
    [...document.querySelectorAll(selector)]))];
  const seen = new Set();
  const reviews = [];
  for (const card of cards) {
    const body = bodySelectors.map(selector => card.querySelector(selector)).find(Boolean);
    let text = (body?.innerText || body?.textContent || '').trim();
    if (!text) {
      const paragraphs = [...card.querySelectorAll('p')].map(p => p.innerText.trim());
      text = paragraphs.sort((a, b) => b.length - a.length)[0] || '';
    }
    text = text.replace(/\s+/g, ' ').trim();
    if (!text || text.length > 2000) continue;
    const normalized = text.toLocaleLowerCase('ru');
    if (seen.has(normalized)) continue;
    seen.add(normalized);
    reviews.push({ id: String(reviews.length + 1), text });
  }
  return { reviews, pageTitle: document.title, pageUrl: location.href };
})()
