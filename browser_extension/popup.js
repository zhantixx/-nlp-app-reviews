const API_URL = "http://127.0.0.1:8766";
const input = document.querySelector("#reviewInput");
const count = document.querySelector("#characterCount");
const status = document.querySelector("#status");
const message = document.querySelector("#message");
const result = document.querySelector("#result");
const analyzeButton = document.querySelector("#analyzeButton");
const selectionButton = document.querySelector("#selectionButton");
const collectButton = document.querySelector("#collectButton");
const pageResult = document.querySelector("#pageResult");
const sentimentFilter = document.querySelector("#sentimentFilter");
const topicFilter = document.querySelector("#topicFilter");
const reviewSearch = document.querySelector("#reviewSearch");
let pageReviews = [];

function showMessage(text) {
  message.textContent = text;
  message.hidden = !text;
}

function updateCount() {
  count.textContent = `${input.value.length} / 2000`;
}

function setBusy(busy) {
  analyzeButton.disabled = busy;
  analyzeButton.textContent = busy ? "Анализируем…" : "Анализировать →";
}

function percent(value) {
  return `${(Number(value) * 100).toFixed(1).replace(".", ",")}%`;
}

function setMode(mode) {
  const page = mode === "page";
  document.querySelector("#pageMode").hidden = !page;
  document.querySelector("#singleMode").hidden = page;
  result.hidden = page || !result.dataset.ready;
  for (const [id, active] of [["pageTab", page], ["singleTab", !page]]) {
    const tab = document.querySelector(`#${id}`);
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-pressed", String(active));
  }
  showMessage("");
}

async function checkHealth() {
  try {
    const response = await fetch(`${API_URL}/health`, { cache: "no-store" });
    if (!response.ok) throw new Error("offline");
    status.textContent = "Модель готова";
    status.classList.add("online");
    showMessage("");
  } catch {
    status.textContent = "Сервер не запущен";
    status.classList.remove("online");
    showMessage("Запустите локальный сервер: python src/bert_extension_server.py");
  }
}

async function selectedTextFromPage() {
  if (!globalThis.chrome?.tabs || !globalThis.chrome?.scripting) {
    throw new Error("Выделение доступно только в установленном расширении браузера.");
  }
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) throw new Error("Не удалось получить активную вкладку.");
  const [entry] = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    func: () => window.getSelection()?.toString() || "",
  });
  return String(entry?.result || "").trim();
}

function displayResult(data) {
  const positive = Number(data.scores?.positive);
  const negative = Number(data.scores?.negative);
  if (![positive, negative].every(Number.isFinite)) throw new Error("Сервер вернул неполный результат.");
  if (!["positive", "negative"].includes(data.sentiment)) throw new Error("Сервер вернул неизвестный класс.");
  const isPositive = data.sentiment === "positive";
  result.hidden = false;
  result.dataset.ready = "true";
  result.classList.toggle("positive", isPositive);
  result.classList.toggle("negative", !isPositive);
  document.querySelector("#sentiment").textContent = isPositive ? "Положительный отзыв" : "Отрицательный отзыв";
  document.querySelector("#verdictIcon").textContent = isPositive ? "↗" : "↘";
  document.querySelector("#confidence").textContent = percent(data.confidence);
  document.querySelector("#positiveScore").textContent = percent(positive);
  document.querySelector("#negativeScore").textContent = percent(negative);
  document.querySelector("#positiveMeter").style.width = `${Math.max(0, Math.min(100, positive * 100))}%`;
  document.querySelector("#negativeMeter").style.width = `${Math.max(0, Math.min(100, negative * 100))}%`;
  document.querySelector("#truncationNote").hidden = !data.truncated;
}

function renderReviews() {
  const query = reviewSearch.value.trim().toLocaleLowerCase("ru");
  const filtered = pageReviews.filter(review =>
    review.text.toLocaleLowerCase("ru").includes(query) &&
    (sentimentFilter.value === "all" || review.sentiment === sentimentFilter.value) &&
    (topicFilter.value === "all" || review.topic === topicFilter.value));
  document.querySelector("#shownCount").textContent = `Показано: ${filtered.length}`;
  for (const pill of document.querySelectorAll("#topicSummary button")) {
    pill.setAttribute("aria-pressed", String(topicFilter.value === pill.dataset.topic));
  }
  const list = document.querySelector("#reviewList");
  list.replaceChildren();
  if (!filtered.length) {
    const empty = document.createElement("p");
    empty.className = "emptyList";
    empty.textContent = "По выбранным фильтрам отзывов нет.";
    list.append(empty);
    return;
  }
  const fragment = document.createDocumentFragment();
  for (const review of filtered) {
    const card = document.createElement("article");
    card.className = `reviewCard ${review.sentiment}`;
    const meta = document.createElement("div");
    meta.className = "reviewMeta";
    const tag = document.createElement("span");
    tag.className = "sentimentTag";
    tag.textContent = `${review.sentiment === "positive" ? "Положительный" : "Отрицательный"} · ${percent(review.confidence)}`;
    const topic = document.createElement("span");
    topic.className = "topicTag";
    topic.textContent = review.topic;
    meta.append(tag, topic);
    const body = document.createElement("p");
    body.textContent = review.text;
    card.append(meta, body);
    fragment.append(card);
  }
  list.append(fragment);
}

function displayPageResults(reviews) {
  pageReviews = reviews;
  reviewSearch.value = "";
  pageResult.hidden = false;
  document.querySelector("#totalCount").textContent = reviews.length;
  document.querySelector("#positiveCount").textContent = reviews.filter(r => r.sentiment === "positive").length;
  document.querySelector("#negativeCount").textContent = reviews.filter(r => r.sentiment === "negative").length;
  const topics = new Map();
  for (const review of reviews) topics.set(review.topic, (topics.get(review.topic) || 0) + 1);
  topicFilter.replaceChildren(new Option("Все темы", "all"));
  const summary = document.querySelector("#topicSummary");
  summary.replaceChildren();
  for (const [topic, amount] of [...topics].sort((a, b) => b[1] - a[1])) {
    topicFilter.add(new Option(`${topic} (${amount})`, topic));
    const pill = document.createElement("button");
    pill.type = "button";
    pill.dataset.topic = topic;
    pill.addEventListener("click", () => {
      topicFilter.value = topicFilter.value === topic ? "all" : topic;
      renderReviews();
    });
    pill.textContent = `${topic}: ${amount}`;
    summary.append(pill);
  }
  sentimentFilter.value = "all";
  topicFilter.value = "all";
  renderReviews();
}

async function collectPageReviews() {
  if (!globalThis.chrome?.tabs || !globalThis.chrome?.scripting) {
    throw new Error("Сбор отзывов доступен только в установленном расширении браузера.");
  }
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) throw new Error("Не удалось получить активную вкладку.");
  const [entry] = await chrome.scripting.executeScript({
    target: { tabId: tab.id },
    files: ["extract_reviews.js"],
  });
  return entry?.result?.reviews || [];
}

async function analyzePage() {
  showMessage("");
  collectButton.disabled = true;
  pageResult.hidden = true;
  try {
    collectButton.textContent = "Собираем отзывы…";
    const found = await collectPageReviews();
    if (!found.length) throw new Error("Отзывы на этой странице не найдены. Откройте список отзывов и прокрутите его.");
    const all = [];
    for (let start = 0; start < found.length; start += 100) {
      collectButton.textContent = `Анализируем ${Math.min(start + 100, found.length)} / ${found.length}…`;
      const response = await fetch(`${API_URL}/analyze-batch`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reviews: found.slice(start, start + 100) }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Не удалось проанализировать отзывы.");
      all.push(...data.reviews);
    }
    displayPageResults(all);
    const saved = await fetch(`${API_URL}/save-analysis`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reviews: all }),
    });
    if (!saved.ok) throw new Error("Анализ выполнен, но передать отзывы в сайт не удалось.");
  } catch (error) {
    showMessage(error.message || "Не удалось собрать отзывы.");
  } finally {
    collectButton.disabled = false;
    collectButton.textContent = "Собрать и разделить отзывы →";
  }
}

async function analyze() {
  const text = input.value.trim();
  if (!text) {
    result.hidden = true;
    showMessage("Введите отзыв или возьмите выделенный текст со страницы.");
    input.focus();
    return;
  }
  showMessage("");
  setBusy(true);
  try {
    const response = await fetch(`${API_URL}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Не удалось выполнить анализ.");
    displayResult(data);
  } catch (error) {
    result.hidden = true;
    showMessage(error.message || "Не удалось связаться с локальной моделью.");
    if (error instanceof TypeError) await checkHealth();
  } finally {
    setBusy(false);
  }
}

input.addEventListener("input", updateCount);
document.querySelector("#pageTab").addEventListener("click", () => setMode("page"));
document.querySelector("#singleTab").addEventListener("click", () => setMode("single"));
collectButton.addEventListener("click", analyzePage);
sentimentFilter.addEventListener("change", renderReviews);
topicFilter.addEventListener("change", renderReviews);
reviewSearch.addEventListener("input", renderReviews);
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) analyze();
});
analyzeButton.addEventListener("click", analyze);
selectionButton.addEventListener("click", async () => {
  showMessage("");
  try {
    const selected = await selectedTextFromPage();
    if (!selected) throw new Error("Сначала выделите отзыв на открытой странице.");
    input.value = selected.slice(0, 2000);
    updateCount();
    input.focus();
  } catch (error) {
    showMessage(error.message || "Не удалось получить выделенный текст.");
  }
});
updateCount();
checkHealth();
