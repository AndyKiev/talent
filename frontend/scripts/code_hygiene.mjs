import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { extname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";
import * as prettier from "prettier";

const FRONTEND = resolve(fileURLToPath(import.meta.url), "../..");
const MODE = process.argv.includes("--fix") ? "fix" : "check";
const CODE_EXT = new Set([".ts", ".tsx", ".js", ".mjs", ".cjs"]);
const STYLE_EXT = new Set([".css"]);
const SKIP = [/^src\/routeTree\.gen\.ts$/, /^public\//, /^dist\//, /^vite\.config\.ts$/];
const KEEP_COMMENT =
    /^(\/\/\/\s*<reference|\/[/*]\s*(eslint-|@ts-|prettier-ignore|#__PURE__|@__PURE__|@vite-ignore|global\s))/;

const TYPOGRAPHY = new Map(
    [
        [0x2014, "-"],
        [0x2013, "-"],
        [0x2212, "-"],
        [0x2192, "->"],
        [0x2190, "<-"],
        [0x2194, "<->"],
        [0x21d2, "=>"],
        [0x2026, "..."],
        [0x2018, "'"],
        [0x2019, "'"],
        [0x201a, "'"],
        [0x201c, String.fromCodePoint(0xab)],
        [0x201d, String.fromCodePoint(0xbb)],
        [0x201e, String.fromCodePoint(0xab)],
        [0x00a0, " "],
        [0x202f, " "],
        [0x2009, " "],
        [0x00d7, "x"],
        [0x2264, "<="],
        [0x2265, ">="],
        [0x2260, "!="],
        [0x2248, "~"],
        [0x2022, "-"],
        [0x00b7, "-"],
        [0x200b, ""],
        [0x200c, ""],
        [0x200d, ""],
        [0x2060, ""],
        [0xfeff, ""],
    ].map(([code, ascii]) => [String.fromCodePoint(code), ascii]),
);
const TYPOGRAPHY_RE = new RegExp(`[${[...TYPOGRAPHY.keys()].join("")}]`, "g");
const EMOJI_RE = /\p{Extended_Pictographic}/u;

const git = (...args) => execFileSync("git", args, { cwd: FRONTEND, encoding: "utf8", maxBuffer: 64 << 20 });

const foreignFiles = () => {
    const me = new Set((process.env.HYGIENE_OWNERS || git("config", "user.name")).split(",").map((n) => n.trim()));
    const out = git("log", "--diff-filter=A", "--format=@%an", "--name-only", "--relative", "--", ".");
    const created = new Map();
    let author = "";
    for (const line of out.split("\n")) {
        if (line.startsWith("@")) author = line.slice(1);
        else if (line.trim()) created.set(line.trim(), author);
    }
    return new Set([...created].filter(([, a]) => !me.has(a)).map(([f]) => f));
};

const listFiles = () => {
    const foreign = foreignFiles();
    return git("ls-files", "--cached", "--others", "--exclude-standard", "--", ".")
        .split("\n")
        .map((f) => f.trim())
        .filter((f) => f && (CODE_EXT.has(extname(f)) || STYLE_EXT.has(extname(f))))
        .filter((f) => !SKIP.some((re) => re.test(f)))
        .filter((f) => !foreign.has(f));
};

const lineStart = (text, i) => text.lastIndexOf("\n", i - 1) + 1;
const lineEnd = (text, i) => {
    const n = text.indexOf("\n", i);
    return n === -1 ? text.length : n;
};

const widen = (text, start, end) => {
    const ls = lineStart(text, start);
    const le = lineEnd(text, end);
    const before = text.slice(ls, start);
    const after = text.slice(end, le);
    if (!before.trim() && !after.trim()) return [ls, Math.min(le + 1, text.length)];
    let s = start;
    while (s > ls && (text[s - 1] === " " || text[s - 1] === "\t")) s--;
    return [s, end];
};

const codeComments = (file, text) => {
    const kind = file.endsWith(".tsx")
        ? ts.ScriptKind.TSX
        : file.endsWith(".ts")
          ? ts.ScriptKind.TS
          : ts.ScriptKind.JSX;
    const sf = ts.createSourceFile(file, text, ts.ScriptTarget.Latest, true, kind);
    const ranges = new Map();
    const add = (start, end) => ranges.set(start, Math.max(end, ranges.get(start) ?? 0));
    const visit = (node) => {
        if (ts.isJsxExpression(node) && !node.expression) {
            const body = text.slice(node.getStart(sf) + 1, node.end - 1);
            const comments = ts.getLeadingCommentRanges(body, 0) ?? [];
            if (!comments.some((c) => KEEP_COMMENT.test(body.slice(c.pos, c.end)))) add(node.getStart(sf), node.end);
            return;
        }
        if (node.kind === ts.SyntaxKind.JsxText) return;
        const children = node.getChildren(sf);
        if (children.length === 0 || node.kind === ts.SyntaxKind.EndOfFileToken) {
            for (const c of ts.getLeadingCommentRanges(text, node.pos) ?? []) {
                if (!KEEP_COMMENT.test(text.slice(c.pos, c.end))) add(c.pos, c.end);
            }
        }
        children.forEach(visit);
    };
    visit(sf);
    return [...ranges].sort((a, b) => a[0] - b[0]);
};

const styleComments = (text) => {
    const out = [];
    const re = /\/\*[\s\S]*?\*\//g;
    for (let m = re.exec(text); m; m = re.exec(text)) out.push([m.index, m.index + m[0].length]);
    return out;
};

const stripComments = (file, text) => {
    const ranges = STYLE_EXT.has(extname(file)) ? styleComments(text) : codeComments(file, text);
    let out = text;
    for (const [start, end] of ranges.reverse()) {
        const [s, e] = widen(out, start, end);
        out = out.slice(0, s) + out.slice(e);
    }
    return { text: out, count: ranges.length };
};

const lineOf = (text, i) => text.slice(0, i).split("\n").length;

const main = async () => {
    const files = listFiles();
    const problems = [];
    let changed = 0;
    for (const file of files) {
        const path = resolve(FRONTEND, file);
        const original = readFileSync(path, "utf8");
        const stripped = stripComments(file, original);
        let next = stripped.text.replace(TYPOGRAPHY_RE, (ch) => TYPOGRAPHY.get(ch));
        const options = { ...(await prettier.resolveConfig(path)), filepath: path };
        if (MODE === "fix") {
            try {
                next = await prettier.format(next, options);
            } catch (e) {
                problems.push(`${file}: prettier failed: ${String(e.message).split(String.fromCharCode(10))[0]}`);
                continue;
            }
            if (next !== original) {
                writeFileSync(path, next, "utf8");
                changed++;
            }
        } else {
            if (stripped.count) problems.push(`${file}: ${stripped.count} comment(s)`);
            const typo = original.search(TYPOGRAPHY_RE);
            if (typo !== -1) problems.push(`${file}:${lineOf(original, typo)}: typographic character`);
            if (!(await prettier.check(original, options))) problems.push(`${file}: not formatted (prettier)`);
        }
        const emoji = next.search(EMOJI_RE);
        if (emoji !== -1) problems.push(`${file}:${lineOf(next, emoji)}: emoji`);
    }
    for (const p of problems) console.error(p);
    const scope = `${files.length} files`;
    if (MODE === "fix") console.log(`code_hygiene --fix: ${changed} changed of ${scope}`);
    else
        console.log(`code_hygiene --check: ${problems.length ? `${problems.length} problem(s)` : "clean"} in ${scope}`);
    if (problems.length) process.exitCode = 1;
};

await main();
