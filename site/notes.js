/* Renders the learning notes (docs/learning/*.md) in the browser.
 *
 * The site does not carry copies of the notes: it reads the Markdown files
 * when the page is served and turns them into HTML here. Only the Markdown
 * and LaTeX the notes use are supported. Maths becomes MathML, which browsers
 * draw natively, so no external script is needed.
 *
 * Also loaded by tests/test_notes_js.py under Node.
 */
(function (root) {
  "use strict";

  /* ------------------------------------------------------------ LaTeX -> MathML */
  const ID = {
    alpha: "α", beta: "β", gamma: "γ", delta: "δ", epsilon: "ϵ", varepsilon: "ε",
    theta: "θ", kappa: "κ", lambda: "λ", mu: "μ", xi: "ξ", pi: "π", rho: "ρ",
    sigma: "σ", tau: "τ", phi: "ϕ", varphi: "φ", omega: "ω", ell: "ℓ",
    Gamma: "Γ", Delta: "Δ", Sigma: "Σ", Omega: "Ω", infty: "∞", top: "⊤",
  };
  const OP = {
    times: "×", cdot: "⋅", approx: "≈", to: "→", Rightarrow: "⇒", ge: "≥", le: "≤",
    lt: "<", gt: ">", ne: "≠", pm: "±", ast: "∗", cdots: "⋯", dots: "…", ldots: "…",
    lbrace: "{", rbrace: "}", lfloor: "⌊", rfloor: "⌋", mid: "∣", in: "∈",
  };
  const FN = {ln: "ln", exp: "exp", max: "max", min: "min", log: "log"};
  const BIG = {sum: "∑", int: "∫", prod: "∏"};
  const SPACE = {quad: "1em", qquad: "2em", " ": "0.33em", ",": "0.17em", ";": "0.28em"};
  const ACCENT = {hat: "^", widehat: "^", bar: "‾", overline: "‾", tilde: "~"};
  const IGNORE = new Set(["left", "right", "big", "Big", "displaystyle"]);
  const KNOWN = new Set([...Object.keys(ID), ...Object.keys(OP), ...Object.keys(FN), ...Object.keys(BIG),
    ...Object.keys(SPACE), ...Object.keys(ACCENT), ...IGNORE, "frac", "tfrac", "dfrac", "sqrt", "text", "mathrm",
    "mathbb", "mathbf", "operatorname"]);

  const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

  function tokenize(tex) {
    const out = [];
    for (let i = 0; i < tex.length;) {
      const c = tex[i];
      if (c === "\\") {
        const m = /^\\([a-zA-Z]+|.)/.exec(tex.slice(i));
        out.push({t: "cmd", v: m[1]}); i += m[0].length;
      } else if (/\s/.test(c)) { i++; }
      else if (/[0-9.]/.test(c)) {
        const m = /^[0-9]*\.?[0-9]+|^[0-9]+/.exec(tex.slice(i));
        out.push({t: "num", v: m[0]}); i += m[0].length;
      } else { out.push({t: "ch", v: c}); i++; }
    }
    return out;
  }

  function Parser(tokens, display) { this.k = tokens; this.i = 0; this.display = display; this.errors = []; }
  Parser.prototype.peek = function () { return this.k[this.i]; };
  Parser.prototype.next = function () { return this.k[this.i++]; };

  // A sequence of atoms up to "}" or the end.
  Parser.prototype.expr = function () {
    const items = [];
    while (this.i < this.k.length) {
      const t = this.peek();
      if (t.t === "ch" && t.v === "}") break;
      items.push(this.scripted());
    }
    return items.join("");
  };
  Parser.prototype.group = function () {   // a required argument: {…} or one atom
    const t = this.peek();
    if (!t) return "<mrow></mrow>";
    if (t.t === "ch" && t.v === "{") { this.next(); const e = this.expr(); this.next(); return `<mrow>${e}</mrow>`; }
    return this.atom();
  };
  Parser.prototype.rawGroup = function () {  // text inside {…}, unparsed
    const t = this.peek();
    if (!(t && t.t === "ch" && t.v === "{")) return this.next() ? this.k[this.i - 1].v : "";
    this.next(); let depth = 1, s = "";
    while (this.i < this.k.length) {
      const u = this.next();
      if (u.t === "ch" && u.v === "{") depth++;
      if (u.t === "ch" && u.v === "}" && --depth === 0) break;
      s += u.t === "cmd" ? (u.v === " " ? " " : "\\" + u.v) : u.v;
    }
    return s;
  };
  Parser.prototype.scripted = function () {
    const startTok = this.peek();
    const big = startTok && startTok.t === "cmd" && BIG[startTok.v];
    let base = this.atom(), sub = null, sup = null;
    for (;;) {
      const t = this.peek();
      if (!t || t.t !== "ch" || (t.v !== "_" && t.v !== "^" && t.v !== "'")) break;
      this.next();
      if (t.v === "'") { sup = "<mo>′</mo>"; continue; }
      const g = this.group();
      if (t.v === "_") sub = g; else sup = g;
    }
    if (sub === null && sup === null) return base;
    const under = big && this.display && startTok.v !== "int";
    if (sub !== null && sup !== null) return under ? `<munderover>${base}${sub}${sup}</munderover>` : `<msubsup>${base}${sub}${sup}</msubsup>`;
    if (sub !== null) return under ? `<munder>${base}${sub}</munder>` : `<msub>${base}${sub}</msub>`;
    return under ? `<mover>${base}${sup}</mover>` : `<msup>${base}${sup}</msup>`;
  };
  Parser.prototype.atom = function () {
    const t = this.next();
    if (!t) return "";
    if (t.t === "num") return `<mn>${t.v}</mn>`;
    if (t.t === "ch") {
      if (t.v === "{") { const e = this.expr(); this.next(); return `<mrow>${e}</mrow>`; }
      if (/[a-zA-Z]/.test(t.v)) return `<mi>${t.v}</mi>`;
      if (t.v === "-") return "<mo>−</mo>";
      if ("()[]|".includes(t.v)) return `<mo stretchy="false">${esc(t.v)}</mo>`;
      return `<mo>${esc(t.v)}</mo>`;
    }
    const c = t.v;
    if (ID[c]) return `<mi>${ID[c]}</mi>`;
    if (OP[c]) return `<mo>${esc(OP[c])}</mo>`;
    if (FN[c]) return `<mi>${FN[c]}</mi><mo>&#x2061;</mo>`;
    if (BIG[c]) return `<mo>${BIG[c]}</mo>`;
    if (SPACE[c]) return `<mspace width="${SPACE[c]}"></mspace>`;
    if (IGNORE.has(c)) return "";
    if (ACCENT[c]) return `<mover accent="true">${this.group()}<mo stretchy="${c.startsWith("wide") || c === "overline"}">${ACCENT[c]}</mo></mover>`;
    if (c === "frac" || c === "tfrac" || c === "dfrac") { const a = this.group(), b = this.group(); return `<mfrac>${a}${b}</mfrac>`; }
    if (c === "sqrt") return `<msqrt>${this.group()}</msqrt>`;
    if (c === "text" || c === "mathrm" || c === "operatorname") return `<mtext>${esc(this.rawGroup())}</mtext>`;
    if (c === "mathbb") return `<mi mathvariant="double-struck">${esc(this.rawGroup())}</mi>`;
    if (c === "mathbf") { const s = esc(this.rawGroup()); return /^\d+$/.test(s) ? `<mn mathvariant="bold">${s}</mn>` : `<mi mathvariant="bold">${s}</mi>`; }
    this.errors.push(c);
    return `<merror><mtext>\\${esc(c)}</mtext></merror>`;
  };

  function tex(source, display) {
    const p = new Parser(tokenize(source), display);
    let out = "";
    while (p.i < p.k.length) { out += p.expr(); if (p.i < p.k.length) p.next(); }  // stray "}"
    texErrors.push(...p.errors);
    return `<math xmlns="http://www.w3.org/1998/Math/MathML"${display ? ' display="block"' : ""}><mrow>${out}</mrow></math>`;
  }
  const texErrors = [];

  /* ------------------------------------------------------------ Markdown -> HTML */
  const slug = s => s.toLowerCase().replace(/<[^>]+>/g, "").replace(/[^\w\s-]/g, "").trim().replace(/\s+/g, "-");

  function inline(s, opts) {
    const keep = [];
    const hold = h => { keep.push(h); return `\u0000${keep.length - 1}\u0000`; };
    s = s.replace(/`([^`]+)`/g, (_, c) => hold(`<code>${esc(c)}</code>`));
    s = s.replace(/\$([^$\n]+?)\$/g, (_, m) => hold(tex(m, false)));
    s = esc(s);
    s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, t, href) => hold(`<a href="${(opts && opts.link ? opts.link(href) : href).replace(/"/g, "&quot;")}">${t}</a>`));
    s = s.replace(/\*\*([\s\S]+?)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/(^|[^\w*])\*([^*\s](?:[^*]*[^*\s])?)\*(?!\w)/g, "$1<em>$2</em>");
    s = s.replace(/(^|[^\w])_([^_\s](?:[^_]*[^_\s])?)_(?!\w)/g, "$1<em>$2</em>");
    for (let n = 0; n < 3 && s.includes("\u0000"); n++) s = s.replace(/\u0000(\d+)\u0000/g, (_, i) => keep[+i]);
    return s;
  }

  const LIST = /^(\s*)([-*+]|\d+\.)\s+(.*)$/;
  const isBlockStart = l => /^(#{1,6}\s|\$\$|---+\s*$|\||<details|<\/details)/.test(l) || LIST.test(l);

  function render(md, opts) {
    const lines = md.replace(/\r\n?/g, "\n").split("\n");
    let i = 0, html = "";
    while (i < lines.length) {
      const l = lines[i];
      if (!l.trim()) { i++; continue; }
      let m;
      if (l.trim().startsWith("$$")) {                         // display maths
        let body = l.trim().slice(2);
        if (body.includes("$$")) { body = body.slice(0, body.indexOf("$$")); i++; }
        else { i++; while (i < lines.length && !lines[i].includes("$$")) body += "\n" + lines[i++]; body += "\n" + (lines[i] || "").slice(0, (lines[i] || "").indexOf("$$")); i++; }
        html += `<div class="math">${tex(body, true)}</div>`;
      } else if ((m = /^(#{1,6})\s+(.*)$/.exec(l))) {
        const n = m[1].length, h = inline(m[2], opts);
        html += `<h${n} id="${slug(h)}">${h}</h${n}>`; i++;
      } else if (/^---+\s*$/.test(l)) { html += "<hr>"; i++; }
      else if (l.trim().startsWith("<details")) {              // folded answer
        const sum = /<summary>(.*?)<\/summary>/.exec(l);
        let summary = sum ? sum[1] : "", body = [];
        i++;
        if (!sum && i < lines.length && (m = /<summary>(.*?)<\/summary>/.exec(lines[i]))) { summary = m[1]; i++; }
        let depth = 1;
        while (i < lines.length) {
          if (lines[i].trim().startsWith("<details")) depth++;
          if (lines[i].trim().startsWith("</details>") && --depth === 0) break;
          body.push(lines[i++]);
        }
        i++;
        html += `<details><summary>${inline(summary, opts)}</summary>${render(body.join("\n"), opts)}</details>`;
      } else if (l.trim().startsWith("|") && i + 1 < lines.length && /^\s*\|?\s*:?-{2,}/.test(lines[i + 1])) {
        const cells = r => r.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim());
        const align = cells(lines[i + 1]).map(c => c.endsWith(":") ? (c.startsWith(":") ? "center" : "right") : "");
        const att = j => align[j] ? ` style="text-align:${align[j]}"` : "";
        let t = "<table><thead><tr>" + cells(l).map((c, j) => `<th${att(j)}>${inline(c, opts)}</th>`).join("") + "</tr></thead><tbody>";
        i += 2;
        while (i < lines.length && lines[i].trim().startsWith("|")) { t += "<tr>" + cells(lines[i]).map((c, j) => `<td${att(j)}>${inline(c, opts)}</td>`).join("") + "</tr>"; i++; }
        html += t + "</tbody></table>";
      } else if (LIST.test(l)) {
        const r = list(lines, i, opts); html += r.html; i = r.i;
      } else {                                                 // paragraph
        const para = [l.trim()]; i++;
        while (i < lines.length && lines[i].trim() && !isBlockStart(lines[i])) para.push(lines[i++].trim());
        html += `<p>${inline(para.join("\n"), opts)}</p>`;
      }
    }
    return html;
  }

  // A list starting at lines[i]; nested lists are deeper-indented items.
  function list(lines, i, opts) {
    const first = LIST.exec(lines[i]), indent = first[1].length, ordered = /\d/.test(first[2]);
    const start = ordered ? parseInt(first[2], 10) : 1;
    const items = [];
    while (i < lines.length) {
      const m = LIST.exec(lines[i]);
      if (m && m[1].length === indent) { items.push([m[3]]); i++; continue; }
      if (m && m[1].length > indent) { items[items.length - 1].push(lines[i]); i++; continue; }
      const l = lines[i];
      if (l.trim() && /^\s+/.test(l) && !m) { items[items.length - 1].push(l); i++; continue; }
      if (!l.trim()) {                                         // blank: the list goes on only if more follows
        let j = i; while (j < lines.length && !lines[j].trim()) j++;
        const n = LIST.exec(lines[j] || "");
        if (j < lines.length && ((n && n[1].length >= indent && (n[1].length > indent || /\d/.test(n[2]) === ordered)) || (/^\s{2,}/.test(lines[j]) && !n))) { i = j; continue; }
      }
      break;
    }
    const li = items.map(([head, ...rest]) => {
      const text = [head], sub = [];
      rest.forEach(r => (sub.length || LIST.test(r) ? sub : text).push(r));
      const nested = sub.length ? render(sub.map(s => s.slice(indent + 2)).join("\n"), opts) : "";
      return `<li>${inline(text.map(t => t.trim()).join("\n"), opts)}${nested}</li>`;
    }).join("");
    const tag = ordered ? "ol" : "ul";
    return {html: `<${tag}${ordered && start !== 1 ? ` start="${start}"` : ""}>${li}</${tag}>`, i};
  }

  /* ------------------------------------------------------------ interview questions */
  const QA = /\*\*Q\d+\.\*\*\s*([\s\S]+?)\n\n<details><summary>Answer<\/summary>\n\n([\s\S]+?)\n\n<\/details>/g;
  function questions(md, opts) {
    const out = []; let m;
    QA.lastIndex = 0;
    while ((m = QA.exec(md))) out.push({q: inline(m[1].split(/\s+/).join(" "), opts), a: render(m[2], opts)});
    return out;
  }

  root.Notes = {render, inline, tex, questions, texErrors, KNOWN};
  if (typeof module !== "undefined") module.exports = root.Notes;
})(typeof window !== "undefined" ? window : globalThis);
