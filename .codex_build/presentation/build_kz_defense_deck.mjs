import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const workspaceDir = "C:/Users/auelk/nlp-app-reviews";
const skillDir = "C:/Users/auelk/.codex/plugins/cache/openai-primary-runtime/presentations/26.1011.11113/skills/presentations";
const runtimePython = "C:/Users/auelk/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe";
const runtimeNodeModules = "C:/Users/auelk/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules";
const buildDir = path.join(workspaceDir, ".codex_build", "presentation");
const previewDir = path.join(buildDir, "previews");
const finalPath = path.join(workspaceDir, "output", "presentations", "nlp_app_reviews_defense_kz_v4.pptx");

const W = 1280;
const H = 720;
const c = {
  bg: "#F4F4F2",
  paper: "#FFFFFF",
  ink: "#111111",
  muted: "#747474",
  line: "#E1E1DE",
  aqua: "#05D6B3",
  aquaDark: "#00A98E",
  dark: "#191919",
  pale: "#ECECEA",
  lilac: "#D9D8E2",
};

async function writeBlob(filePath, blob) {
  await fs.writeFile(filePath, new Uint8Array(await blob.arrayBuffer()));
}

async function readImageBlob(imagePath) {
  const bytes = await fs.readFile(imagePath);
  return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
}

function rect(slide, left, top, width, height, fill, line = "none") {
  slide.shapes.add({
    geometry: "rect",
    position: { left, top, width, height },
    fill,
    line: { style: "solid", fill: line, width: line === "none" ? 0 : 1 },
  });
}

function line(slide, left, top, width, fill = c.aqua) {
  rect(slide, left, top, width, 3, fill);
}

function text(slide, value, position, style = {}) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    position,
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = value;
  shape.text.style = {
    fontFace: "Aptos",
    fontSize: style.fontSize ?? 18,
    color: style.color ?? c.ink,
    bold: style.bold ?? false,
    alignment: style.alignment ?? "left",
    verticalAlignment: style.verticalAlignment ?? "top",
  };
  return shape;
}

function title(slide, first, accent, y = 62) {
  text(slide, first, { left: 72, top: y, width: 520, height: 40 }, {
    fontSize: 28, bold: true, color: c.ink,
  });
  text(slide, accent, { left: 72, top: y + 34, width: 560, height: 42 }, {
    fontSize: 30, bold: true, color: c.aquaDark,
  });
}

function footer(slide, page, dark = false) {
  const color = dark ? "#D6D6D0" : "#9A9A94";
  text(slide, "PIKIRLENS / NLP", { left: 72, top: 662, width: 260, height: 22 }, {
    fontSize: 10, bold: true, color,
  });
  text(slide, String(page).padStart(2, "0"), { left: 1160, top: 660, width: 48, height: 24 }, {
    fontSize: 11, bold: true, color, alignment: "right",
  });
}

function miniStat(slide, value, label, x, y, dark = false) {
  text(slide, value, { left: x, top: y, width: 150, height: 34 }, {
    fontSize: 27, bold: true, color: c.aquaDark,
  });
  text(slide, label, { left: x, top: y + 38, width: 170, height: 38 }, {
    fontSize: 12, color: dark ? "#D6D6D0" : c.muted,
  });
}

function squareBullet(slide, x, y, fill = c.aqua) {
  rect(slide, x, y + 6, 9, 9, fill);
}

function smallCopy(slide, value, x, y, width, dark = false) {
  text(slide, value, { left: x, top: y, width, height: 62 }, {
    fontSize: 13, color: dark ? "#D7D7D2" : c.muted,
  });
}

function timelineItem(slide, n, label, body, x, y, w) {
  squareBullet(slide, x, y - 28);
  line(slide, x + 22, y - 20, w - 30, c.aqua);
  text(slide, n, { left: x, top: y, width: 44, height: 24 }, {
    fontSize: 15, bold: true, color: c.aquaDark,
  });
  text(slide, label, { left: x, top: y + 25, width: w, height: 25 }, {
    fontSize: 14, bold: true, color: c.ink,
  });
  smallCopy(slide, body, x, y + 56, w);
}

function donut(slide, x, y, size, main, secondary = c.lilac) {
  slide.shapes.add({
    geometry: "ellipse",
    position: { left: x, top: y, width: size, height: size },
    fill: secondary,
    line: { style: "solid", fill: "none", width: 0 },
  });
  slide.shapes.add({
    geometry: "arc",
    position: { left: x, top: y, width: size, height: size },
    fill: c.aqua,
    line: { style: "solid", fill: c.aqua, width: Math.round(size * 0.22) },
    adjustments: { startAngle: 0, endAngle: Math.round(main * 3.6) },
  });
  slide.shapes.add({
    geometry: "ellipse",
    position: { left: x + size * 0.29, top: y + size * 0.29, width: size * 0.42, height: size * 0.42 },
    fill: c.paper,
    line: { style: "solid", fill: c.paper, width: 0 },
  });
}

async function png(slide, imagePath, position, fit = "contain") {
  const blob = await readImageBlob(imagePath);
  slide.images.add({
    blob,
    contentType: "image/png",
    alt: path.basename(imagePath),
    fit,
    position,
  });
}

function applyBg(slide) {
  slide.background.fill = c.bg;
  rect(slide, 32, 28, W - 64, H - 56, c.paper);
}

async function main() {
  process.env.RUNTIME_NODE_MODULES = runtimeNodeModules;
  process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES = runtimeNodeModules;

  await fs.mkdir(previewDir, { recursive: true });
  await fs.mkdir(path.dirname(finalPath), { recursive: true });

  const deck = Presentation.create({ slideSize: { width: W, height: H } });
  const slides = Array.from({ length: 8 }, () => {
    const s = deck.slides.add();
    applyBg(s);
    return s;
  });

  {
    const s = slides[0];
    title(s, "PIKIRLENS", "& NLP PROJECT", 88);
    text(s, "Мобильді қосымша пікірлерін автоматты түсіндіру құралы", {
      left: 72, top: 190, width: 500, height: 66,
    }, { fontSize: 21, color: c.ink, bold: true });
    smallCopy(s, "Жоба көп пікірді қолмен оқуды азайтады: тональдікті анықтайды, маңызды сөздерді көрсетеді және ұқсас шағымдарды табады.", 72, 282, 465);
    line(s, 72, 390, 96);
    miniStat(s, "44 250", "жиналған пікір", 72, 426);
    miniStat(s, "3", "тіл: kk / ru / en", 250, 426);
    miniStat(s, "0.834", "fastText accuracy", 428, 426);
    rect(s, 730, 98, 360, 360, c.pale);
    rect(s, 762, 130, 296, 296, c.paper, c.line);
    text(s, "review", { left: 812, top: 202, width: 210, height: 50 }, {
      fontSize: 42, bold: true, color: c.ink, alignment: "center",
    });
    text(s, "→ insight", { left: 812, top: 268, width: 210, height: 44 }, {
      fontSize: 31, bold: true, color: c.aquaDark, alignment: "center",
    });
    smallCopy(s, "7-апта қорғауы · браузер кеңейтілімі", 762, 500, 290);
    footer(s, 1);
  }

  {
    const s = slides[1];
    title(s, "PROJECT", "& PROBLEM", 66);
    rect(s, 72, 188, 402, 270, c.dark);
    text(s, "НЕГІЗГІ МӘСЕЛЕ", { left: 108, top: 224, width: 280, height: 34 }, {
      fontSize: 22, bold: true, color: c.paper,
    });
    line(s, 108, 276, 126);
    smallCopy(s, "App Store және Google Play пікірлерінде бір мәселе жүздеген рет әртүрлі сөзбен жазылады. Қолмен оқу көп уақыт алады, ал маңызды сигнал жоғалып кетеді.", 108, 312, 300, true);
    const xs = [548, 760, 972];
    const labels = [
      ["01", "Көп пікір", "Мыңдаған мәтін ішінен негізгі ойды тез шығару керек."],
      ["02", "Әртүрлі тіл", "Қазақ, орыс, ағылшын пікірлері бір пайплайнға түседі."],
      ["03", "Әрекет керек", "Команда шағымды көріп, қандай функцияны жөндеу керегін түсінеді."],
    ];
    labels.forEach(([n, h, b], i) => {
      squareBullet(s, xs[i], 205);
      text(s, n, { left: xs[i], top: 248, width: 44, height: 26 }, {
        fontSize: 18, bold: true, color: c.aquaDark,
      });
      text(s, h, { left: xs[i], top: 290, width: 160, height: 30 }, {
        fontSize: 17, bold: true, color: c.ink,
      });
      smallCopy(s, b, xs[i], 332, 158);
    });
    text(s, "PikirLens пікірден қысқа insight жасайды: көңіл күй, маңызды сөздер, ұқсас пікірлер.", {
      left: 548, top: 502, width: 570, height: 56,
    }, { fontSize: 21, bold: true, color: c.ink });
    footer(s, 2);
  }

  {
    const s = slides[2];
    s.background.fill = c.bg;
    rect(s, 32, 28, W - 64, H - 56, c.dark);
    text(s, "DEFENSE", { left: 86, top: 108, width: 240, height: 42 }, {
      fontSize: 31, bold: true, color: c.paper,
    });
    text(s, "INFO", { left: 86, top: 150, width: 160, height: 42 }, {
      fontSize: 31, bold: true, color: c.aqua,
    });
    const items = [
      ["01", "Мәселе", "Пікірлер көп болғанда қандай шешім керек?"],
      ["02", "Дерек", "Корпус қалай жиналды және қалай бөлінді?"],
      ["03", "Модель", "Word2Vec, fastText және classification нәтижесі."],
      ["04", "Демо", "Chrome extension қалай жұмыс істейді?"],
    ];
    items.forEach(([n, h, b], i) => {
      const y = 156 + i * 98;
      text(s, n, { left: 420, top: y, width: 46, height: 24 }, {
        fontSize: 13, bold: true, color: c.aqua,
      });
      line(s, 474, y + 12, 410, c.aqua);
      text(s, h, { left: 914, top: y - 8, width: 130, height: 25 }, {
        fontSize: 14, bold: true, color: c.paper,
      });
      smallCopy(s, b, 914, y + 22, 230, true);
    });
    footer(s, 3, true);
  }

  {
    const s = slides[3];
    title(s, "DATA", "& CORPUS", 66);
    miniStat(s, "18 576", "ағылшын пікірлері", 72, 190);
    miniStat(s, "16 466", "орыс пікірлері", 260, 190);
    miniStat(s, "3 329", "қазақ пікірлері", 448, 190);
    text(s, "Дерек бөлігі жобаның негізі: пікірлер тазаланып, тіл бойынша бөлінді және зерттеу ноутбуктерінде жиілік, PMI, embeddings талдауы жасалды.", {
      left: 760, top: 190, width: 330, height: 110,
    }, { fontSize: 17, color: c.ink });
    await png(s, path.join(workspaceDir, "figures", "word_count_by_language.png"), {
      left: 82, top: 338, width: 720, height: 228,
    });
    rect(s, 846, 360, 250, 158, c.dark);
    text(s, "DATA → NLP", { left: 880, top: 402, width: 180, height: 34 }, {
      fontSize: 25, bold: true, color: c.paper, alignment: "center",
    });
    text(s, "clean · vector · classify", { left: 876, top: 456, width: 190, height: 24 }, {
      fontSize: 14, bold: true, color: c.aqua, alignment: "center",
    });
    footer(s, 4);
  }

  {
    const s = slides[4];
    title(s, "NLP PIPELINE", "& TIMELINE", 66);
    const steps = [
      ["01", "Тазалау", "Сілтеме, пунктуация, артық символдар алынды."],
      ["02", "Токендер", "Пікір мағыналы сөздерге бөлінді."],
      ["03", "Вектор", "Word2Vec / fastText мәтінді санға айналдырды."],
      ["04", "Модель", "Тональдік классификациясы салыстырылды."],
      ["05", "Extension", "Нәтиже браузер кеңейтіліміне шығарылды."],
    ];
    steps.forEach((step, i) => timelineItem(s, ...step, 72 + i * 220, 248, 170));
    rect(s, 72, 520, 970, 3, c.line);
    text(s, "Нәтиже тек ноутбукта қалмай, 7-аптада жұмыс істейтін интерфейске айналды.", {
      left: 72, top: 552, width: 780, height: 44,
    }, { fontSize: 22, bold: true, color: c.ink });
    footer(s, 5);
  }

  {
    const s = slides[5];
    title(s, "RESULTS", "& MODEL", 66);
    const charts = [
      ["positive", "9 666", 62],
      ["negative", "5 813", 37],
      ["fastText", "0.834", 83],
    ];
    charts.forEach(([h, v, p], i) => {
      const x = 130 + i * 330;
      donut(s, x, 180, 166, Number(p));
      text(s, h.toUpperCase(), { left: x - 12, top: 382, width: 190, height: 24 }, {
        fontSize: 13, bold: true, color: c.ink, alignment: "center",
      });
      text(s, v, { left: x - 12, top: 420, width: 190, height: 35 }, {
        fontSize: 28, bold: true, color: c.aquaDark, alignment: "center",
      });
      smallCopy(s, i === 2 ? "ең тұрақты классификация нәтижесі" : "корпустағы тональдік бөлігі", x - 10, 464, 184);
    });
    text(s, "Қорғауда нәтижені ұзақ кестемен емес, ең қажет дәлелмен көрсетеміз: дерек бар, модель салыстырылды, ең жақсы нәтиже extension-ға шығарылды.", {
      left: 106, top: 570, width: 900, height: 42,
    }, { fontSize: 19, color: c.ink });
    footer(s, 6);
  }

  {
    const s = slides[6];
    title(s, "BROWSER", "& EXTENSION", 66);
    rect(s, 104, 168, 430, 338, c.pale);
    rect(s, 132, 200, 374, 274, c.paper, c.line);
    text(s, "PikirLens", { left: 158, top: 226, width: 150, height: 28 }, {
      fontSize: 21, bold: true, color: c.ink,
    });
    line(s, 158, 266, 84);
    rect(s, 158, 300, 292, 74, "#F7F7F5", c.line);
    text(s, "түнгі режим керек, көз ауырады", { left: 176, top: 322, width: 245, height: 28 }, {
      fontSize: 16, color: c.ink,
    });
    rect(s, 158, 398, 132, 42, c.dark);
    text(s, "Analyze", { left: 184, top: 410, width: 80, height: 18 }, {
      fontSize: 13, bold: true, color: c.paper, alignment: "center",
    });
    rect(s, 674, 168, 374, 274, c.dark);
    text(s, "RESULT", { left: 710, top: 212, width: 140, height: 28 }, {
      fontSize: 20, bold: true, color: c.paper,
    });
    line(s, 710, 252, 88);
    text(s, "negative", { left: 710, top: 294, width: 150, height: 28 }, {
      fontSize: 24, bold: true, color: c.aqua,
    });
    smallCopy(s, "Маңызды сөздер: режим, көз, түнгі. Ұқсас пікірлер корпус ішінен табылады.", 710, 346, 250, true);
    text(s, "Extension жобаның практикалық мәнін көрсетеді: модель нәтижесі нақты қолданушы интерфейсінде көрінеді.", {
      left: 104, top: 556, width: 840, height: 48,
    }, { fontSize: 21, bold: true, color: c.ink });
    footer(s, 7);
  }

  {
    const s = slides[7];
    s.background.fill = c.bg;
    rect(s, 32, 28, W - 64, H - 56, c.dark);
    text(s, "DEMO", { left: 86, top: 92, width: 220, height: 42 }, {
      fontSize: 31, bold: true, color: c.paper,
    });
    text(s, "& CONCLUSION", { left: 86, top: 134, width: 330, height: 42 }, {
      fontSize: 31, bold: true, color: c.aqua,
    });
    const demo = [
      ["01", "Серверді іске қосу", ".\\venv\\Scripts\\python.exe src\\extension_server.py"],
      ["02", "Chrome extension ашу", "Developer mode → Load unpacked → browser_extension"],
      ["03", "Пікір енгізу", "Модель таңдалып, нәтиже бірден көрсетіледі"],
    ];
    demo.forEach(([n, h, b], i) => {
      const y = 254 + i * 92;
      text(s, n, { left: 96, top: y, width: 45, height: 24 }, {
        fontSize: 14, bold: true, color: c.aqua,
      });
      line(s, 150, y + 12, 330, c.aqua);
      text(s, h, { left: 516, top: y - 6, width: 280, height: 26 }, {
        fontSize: 17, bold: true, color: c.paper,
      });
      text(s, b, { left: 516, top: y + 28, width: 470, height: 26 }, {
        fontSize: 16, color: "#D7D7D2",
      });
    });
    rect(s, 904, 120, 190, 190, c.paper);
    text(s, "ready", { left: 942, top: 178, width: 116, height: 40 }, {
      fontSize: 33, bold: true, color: c.ink, alignment: "center",
    });
    text(s, "for demo", { left: 942, top: 226, width: 116, height: 26 }, {
      fontSize: 16, bold: true, color: c.aquaDark, alignment: "center",
    });
    text(s, "Қорытынды: PikirLens пікірлерді қолмен оқуды жеңілдетеді және өнімдегі қайталанатын мәселені тез табуға көмектеседі.", {
      left: 96, top: 570, width: 850, height: 48,
    }, { fontSize: 20, bold: true, color: c.paper });
    footer(s, 8, true);
  }

  for (const [index, slide] of deck.slides.items.entries()) {
    const blob = await deck.export({ slide, format: "png", scale: 1 });
    await writeBlob(path.join(previewDir, `slide-${String(index + 1).padStart(2, "0")}.png`), blob);
  }
  const montage = await deck.export({ format: "webp", montage: true, scale: 1 });
  await writeBlob(path.join(previewDir, "deck-montage.webp"), montage);

  const { finalizePresentation } = await import(pathToFileURL(
    path.join(skillDir, "container_tools/artifact_tool_utils.mjs"),
  ).href);
  const stagingDir = path.join(workspaceDir, ".codex-finalizer");
  await fs.mkdir(stagingDir, { recursive: true });
  const candidatePath = path.join(stagingDir, "nlp_app_reviews_defense_kz_candidate_v4.pptx");
  await (await PresentationFile.exportPptx(deck)).save(candidatePath);
  await finalizePresentation({
    explicitTotalSlideCount: 8,
    requiredNativeTableOwnerSlides: [],
    requiredNativeChartOwnerSlides: [],
    workspaceDir,
    candidatePath,
    finalPath,
    pythonExecutable: runtimePython,
    integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
    layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
    layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-heading-fit"],
    fontPolicy: { basis: "design", families: ["Aptos"] },
    verifyArtifactToolImport: true,
    receiptPath: path.join(stagingDir, "nlp_app_reviews_defense_kz_v4.validation.json"),
  });
  console.log(finalPath);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
