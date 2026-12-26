"use strict";
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const make = (tag, text, className) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
};
const toggleMenu = (open) => {
  $("#menu").setAttribute("aria-expanded", open);
  $("#nav").classList.toggle("open", open);
};
$("#menu").onclick = () => toggleMenu(!$("#nav").classList.contains("open"));
document.addEventListener("click", (e) => {
  if (!e.target.closest("#menu")) toggleMenu(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") toggleMenu(false);
});
const sections = $$("main > section");
function highlight() {
  const last = window.scrollY + innerHeight >= document.documentElement.scrollHeight - 3;
  const section = last
    ? sections.at(-1)
    : sections.filter((el) => el.getBoundingClientRect().top <= 145).at(-1) || sections[0];
  const link = $(`nav a[href="#${section.id}"]`);
  if (!link.hasAttribute("aria-current")) {
    $("nav a[aria-current]")?.removeAttribute("aria-current");
    link.setAttribute("aria-current", "location");
  }
}
window.addEventListener("scroll", highlight, { passive: true });
highlight();

// Figure 3 and three additional conceptual outputs from the benchmark.
const slides = [
  ["earth", "Earth", "Bomb", "An Earth-shaped bomb with a burning fuse, Figure 3"],
  ["pear", "Pear", "Water drop", "A pear hanging like a drop of water from a faucet, Qwen-Image"],
  ["queen", "Queen", "Pawn", "A chess queen sees a pawn in the mirror, GPT Image 1.5"],
  ["grapes", "Grapes", "Balloons", "A child holding a floating bunch of grapes, GPT Image 1.5"],
];
let slide = 0;
function selectSlide(index) {
  slide = (index + slides.length) % slides.length;
  const [name, target, source, alt] = slides[slide];
  $("#art").className = `art ${name}`;
  $("#visual").src = `assets/${name}.${slide ? "webp" : "jpg"}`;
  $("#visual").alt = alt;
  $(".target span").textContent = target;
  $(".source span").textContent = source;
  $("#slide-text").textContent = alt;
  $$("#dots button").forEach((button, i) => button.setAttribute("aria-pressed", i === slide));
}
slides.forEach(([, target, source], i) => {
  const button = make("button");
  button.setAttribute("aria-label", `${target} and ${source}`);
  button.onclick = () => selectSlide(i);
  $("#dots").append(button);
});
$(".prev").onclick = () => selectSlide(slide - 1);
$(".next").onclick = () => selectSlide(slide + 1);
$(".showcase").onkeydown = (e) => {
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    e.preventDefault();
    selectSlide(slide + (e.key === "ArrowLeft" ? -1 : 1));
    $("#dots").children[slide].focus();
  }
};
let touchStart;
$("#art").addEventListener(
  "touchstart",
  (e) => {
    touchStart = e.touches[0].clientX;
  },
  { passive: true },
);
$("#art").addEventListener(
  "touchend",
  (e) => {
    const dx = e.changedTouches[0].clientX - touchStart;
    if (Math.abs(dx) > 50) selectSlide(slide - Math.sign(dx));
  },
  { passive: true },
);
selectSlide(0);

const { questions, examples, models, scores } = benchmark;
const levels = [
  "L1 · Target domain",
  "L1 · Source domain",
  "L2 · Structure",
  "L3 · Meaning",
  "L4 · Mapping",
  "L4 · Mapping",
];
let current = 0;
const choices = [];
function showQuestion() {
  const { question, options, gt } = questions[current];
  $("#question").textContent = question;
  $("#level").textContent = levels[current];
  $("#progress").textContent = `${current + 1} / ${questions.length}`;
  $("#answers").replaceChildren();
  function mark(key) {
    choices[current] = key;
    for (const button of $("#answers").children) {
      button.className = button.value === gt ? "correct" : button.value === key ? "wrong" : "";
      button.setAttribute("aria-pressed", button.value === key);
    }
    $("#feedback").textContent = key
      ? (key === gt ? "Matches the reference." : `The annotated answer is ${gt}.`) +
        (current === 5 ? " The generated globe lacks the annotated grid." : "")
      : "";
  }
  for (const [key, text] of Object.entries(options)) {
    const answer = make("button");
    answer.value = key;
    answer.append(make("b", key), make("span", text));
    answer.onclick = () => mark(key);
    $("#answers").append(answer);
  }
  if (choices[current]) mark(choices[current]);
  else $("#feedback").textContent = "";
  $("#prev-question").disabled = current === 0;
  $("#next-question").textContent = current === questions.length - 1 ? "Restart ↻" : "Next question →";
}
function moveQuestion(delta) {
  current += delta;
  if (current === questions.length) {
    current = 0;
    choices.length = 0;
  }
  showQuestion();
  if ($(".quiz-inner").getBoundingClientRect().top < 75)
    $(".quiz-inner").scrollIntoView({ block: "start" });
}
$("#prev-question").onclick = () => moveQuestion(-1);
$("#next-question").onclick = () => moveQuestion(1);
showQuestion();

const comparison = $("#compare");
const imagePath = (sample, i) => `assets/examples/${sample.id}-${i}.webp`;
let filter = "All",
  expanded = false,
  visible = examples;
function compare(sample) {
  $("#meta").textContent = `${sample.category} · ${sample.structure}`;
  $("#compare-title").textContent = sample.title;
  $("#prompt").textContent = sample.prompt;
  $("#outputs").replaceChildren(
    ...models[sample.figure].map((model, i) => {
      const figure = make("figure");
      const image = make("img");
      image.src = imagePath(sample, i);
      image.alt = `${model} output for ${sample.title}`;
      figure.append(image, make("figcaption", model));
      return figure;
    }),
  );
  $("#maps").replaceChildren(
    ...sample.mappings.map((pair) => make("li", `${pair.source_element} → ${pair.target_element}`)),
  );
  $("#origin").textContent = `Figure ${sample.figure} · ID ${sample.id}`;
  $("#next-example").hidden = visible.length === 1;
  $("#next-example").onclick = () => compare(visible[(visible.indexOf(sample) + 1) % visible.length]);
  $("dialog details").open = false;
  if (!comparison.open) comparison.showModal();
  comparison.scrollTop = 0;
}
$("#dismiss").onclick = () => comparison.close();
comparison.onclick = (e) => {
  if (e.target === comparison) comparison.close();
};
function gallery() {
  visible = examples.filter((ex) => filter === "All" || ex.structure === filter.toLowerCase());
  $$("#filters button").forEach((btn) => btn.setAttribute("aria-pressed", btn.value === filter));
  $("#gallery").replaceChildren(
    ...visible.slice(0, expanded ? visible.length : 6).map((sample) => {
      const card = make("button", undefined, "card");
      const cover = make("span", undefined, "image");
      const img = make("img");
      img.src = imagePath(sample, 0);
      img.alt = "";
      img.loading = "lazy";
      cover.append(img);
      const title = make("span", sample.title, "title");
      title.insertAdjacentHTML("beforeend", '<svg aria-hidden="true"><use href="#ext"/></svg>');
      card.append(
        cover,
        title,
        make(
          "small",
          `${sample.structure[0].toUpperCase() + sample.structure.slice(1)} · ${models[sample.figure].length} models`,
        ),
      );
      card.setAttribute("aria-haspopup", "dialog");
      card.onclick = () => compare(sample);
      return card;
    }),
  );
  $("#more").hidden = visible.length <= 6;
  $("#more").textContent = expanded ? "Show fewer examples ↑" : `Show all ${visible.length} examples ↓`;
}
for (const label of ["All", "Fusion", "Replacement", "Juxtaposition"]) {
  const btn = make("button", label);
  btn.value = label;
  btn.onclick = () => {
    filter = label;
    expanded = false;
    gallery();
  };
  $("#filters").append(btn);
}
$("#more").onclick = () => {
  expanded = !expanded;
  gallery();
  if (!expanded) $("#examples").scrollIntoView();
};
gallery();

const columns = [
  "Model",
  "Domain",
  "Structure",
  "Meaning",
  "Mapping",
  "Overall",
  "Efficacy",
  "Logic",
  "Harmony",
  "Overall",
];
const csvHead = [
  "Model",
  "Domain",
  "Structure",
  "Meaning",
  "Mapping",
  "MCQ Overall",
  "Efficacy",
  "Logic",
  "Harmony",
  "Dimension Overall",
];
let setting = "conceptual",
  metric = 5,
  direction = -1;
$("#columns").append(make("th", "#"));
columns.forEach((name, i) => {
  const th = make("th");
  const button = make("button", name);
  button.setAttribute("aria-label", `Sort by ${csvHead[i]}`);
  button.onclick = () => {
    direction = metric === i ? -direction : i === 0 ? 1 : -1;
    metric = i;
    renderScores();
  };
  th.append(button);
  $("#columns").append(th);
});
const format = (v, i) => (i ? v.toFixed(i <= 5 ? 1 : 2) : v);
function renderScores() {
  $("#finding").innerHTML =
    setting === "conceptual"
      ? "<b>Where do models struggle?</b> For all 12 models, accuracy on structure and mapping falls below accuracy on domains and meaning. GPT Image 1.5 scores 97.6% on meaning, but 76.5% on mapping."
      : "<b>What changes when prompts specify the details?</b> Mapping accuracy rises for all 12 models. For Qwen-Image it goes from 61.7% to 88.5%. The descriptive prompts specify correspondences that models otherwise have to infer.";
  const rows = [...scores[setting]].sort(
    (a, b) => direction * (metric ? a[metric] - b[metric] : a[0].localeCompare(b[0])),
  );
  const maxima = columns.map((_, i) => (i ? Math.max(...rows.map((row) => row[i])) : null));
  $$("#columns button").forEach((btn, i) => {
    btn.textContent = columns[i] + (metric === i ? (direction === 1 ? " ↑" : " ↓") : "");
    if (i === metric)
      btn.parentElement.setAttribute("aria-sort", direction === 1 ? "ascending" : "descending");
    else btn.parentElement.removeAttribute("aria-sort");
  });
  $("#scores").replaceChildren(
    ...rows.map((row, index) => {
      const tr = make("tr");
      tr.append(make("td", index + 1));
      row.forEach((val, i) => {
        const td = make("td", format(val, i));
        if (maxima[i] === val) td.classList.add("best");
        if (metric === i) td.classList.add("sorted");
        tr.append(td);
      });
      return tr;
    }),
  );
  const csv = [csvHead, ...rows.map((row) => row.map(format))].map((row) => row.join(",")).join("\r\n");
  $("#csv").href = `data:text/csv;charset=utf-8,${encodeURIComponent(csv)}`;
  $("#csv").download = `vmetaphor-${setting}.csv`;
  $$(".switch button").forEach((btn) =>
    btn.setAttribute("aria-pressed", btn.dataset.setting === setting),
  );
}
$$(".switch button").forEach(
  (btn) =>
    (btn.onclick = () => {
      setting = btn.dataset.setting;
      renderScores();
    }),
);
renderScores();
let copyTimer;
$("#copy").onclick = async () => {
  const code = $("#bib");
  let copied = false;
  try {
    await navigator.clipboard.writeText(code.textContent);
    copied = true;
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents(code);
    selection.removeAllRanges();
    selection.addRange(range);
    try {
      copied = document.execCommand("copy");
    } catch {}
    if (copied) selection.removeAllRanges();
  }
  $("#copy span").textContent = copied ? "Copied!" : "Select and copy";
  clearTimeout(copyTimer);
  copyTimer = setTimeout(() => ($("#copy span").textContent = "Copy BibTeX"), 2200);
};
