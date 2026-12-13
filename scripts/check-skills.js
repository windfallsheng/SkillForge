#!/usr/bin/env node
"use strict";
/**
 * SkillForge 仓库自检（零依赖，Node >= 14）
 *
 *   node scripts/check-skills.js          跑全部检查，有 error 则退出码 1
 *   node scripts/check-skills.js --soft   只报告不失败（本地随手跑）
 *
 * 断言来源：docs/architecture.md（八大机制）+ meta-forge/resources/forge-rules.md
 * （结构规范 / 校验清单）+ skill-doctor/resources/checks.md（体检项）。
 * 改规范必须同步改这里，否则「文档同步自检纪律」仍然只靠人。
 */
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const ROOT = path.resolve(__dirname, "..");
const SOFT = process.argv.includes("--soft");

const errors = [];
const warnings = [];

const fail = (skill, msg) => errors.push(`${skill}：${msg}`);
const warn = (skill, msg) => warnings.push(`${skill}：${msg}`);

const md5 = (file) => crypto.createHash("md5").update(fs.readFileSync(file)).digest("hex");

function parseFrontmatter(text) {
  const m = text.match(/^---\s*\n([\s\S]*?)\n---/);
  if (!m) return {};
  const fm = {};
  for (const line of m[1].split("\n")) {
    const kv = line.match(/^([A-Za-z-]+):\s*(.*)$/);
    if (kv) fm[kv[1]] = kv[2].trim();
  }
  return fm;
}

function skillDirs() {
  return fs
    .readdirSync(ROOT)
    .filter((d) => !d.startsWith("."))
    .filter((d) => {
      const p = path.join(ROOT, d);
      return fs.statSync(p).isDirectory() && fs.existsSync(path.join(p, "SKILL.md"));
    })
    .sort();
}

// 1. frontmatter 与目录名一致
// 2. 必备文件齐全
// 3. CONFIG_VERSION 声明与配置一致（机器可读口径：SKILL.md「当前配置版本为 `N`」）
// 4. 产物模板契约（frontmatter artifact-template 优先，否则回退 resources/reference.html）
// 5. SKILL.md 行数预算（薄入口）
function checkSkill(dir) {
  const isTemplate = dir === "template";
  const base = path.join(ROOT, dir);
  const skillMd = path.join(base, "SKILL.md");
  const text = fs.readFileSync(skillMd, "utf8");
  const fm = parseFrontmatter(text);

  if (!fm.name) fail(dir, "frontmatter 缺 name");
  else if (fm.name !== dir && !isTemplate) fail(dir, `frontmatter name（${fm.name}）与目录名不一致`);
  if (!fm.description) fail(dir, "frontmatter 缺 description");

  for (const f of ["user-config.md", "resources/usage-guide.md"]) {
    if (!fs.existsSync(path.join(base, f))) {
      if (isTemplate) warn(dir, `缺 ${f}`);
      else fail(dir, `缺 ${f}`);
    }
  }

  // 配置版本：配置文件与 SKILL.md 声明必须一致
  const cfg = path.join(base, "user-config.md");
  if (fs.existsSync(cfg)) {
    const actual = (fs.readFileSync(cfg, "utf8").match(/^CONFIG_VERSION:\s*(\d+)/m) || [])[1];
    const declared = (text.match(/当前配置版本为\s*`?(\d+)`?/) || [])[1];
    if (!actual) fail(dir, "user-config.md 缺 CONFIG_VERSION");
    else if (!declared) fail(dir, `SKILL.md 缺「当前配置版本为 \`N\`」声明（配置为 ${actual}）`);
    else if (actual !== declared) fail(dir, `配置版本不一致：user-config ${actual} vs SKILL.md 声明 ${declared}`);
  }

  // 产物模板契约
  const tpl = fm["artifact-template"] || "resources/reference.html";
  const tplPath = path.join(base, tpl);
  if (fs.existsSync(tplPath)) {
    const html = fs.readFileSync(tplPath, "utf8");
    const stamp = (html.match(/<meta\s+name="sf-template"\s+content="([^"]+)"/) || [])[1];
    const want = fm["artifact-stamp-prefix"] || dir;
    if (!stamp) fail(dir, `模板 ${tpl} 缺 sf-template 版本戳`);
    else {
      const [prefix, n] = stamp.split("@");
      if (prefix !== want) fail(dir, `模板版本戳前缀 ${prefix} 与技能名 ${want} 不一致（别名须用 artifact-stamp-prefix 登记）`);
      if (!(parseInt(n, 10) >= 1)) fail(dir, `模板版本戳版本号非法：${stamp}`);
    }
    if (!text.includes(tpl) && !text.includes(path.basename(tpl))) {
      warn(dir, `SKILL.md 未标注先 Read 模板（${tpl}）`);
    }
  } else if (fm["artifact-template"]) {
    fail(dir, `声明的模板不存在：${tpl}`);
  }

  const lines = text.split("\n").length;
  if (lines > 300) warn(dir, `SKILL.md ${lines} 行，超出薄入口预算（建议 ≤160）`);
  else if (lines > 160) warn(dir, `SKILL.md ${lines} 行，偏离薄入口（建议 ≤160）`);
}

// 使用指引双版：各技能副本必须完全一致（单一真相源）
function checkGuides(dirs) {
  for (const name of ["skillforge-guide.txt", "skillforge-guide.html"]) {
    const groups = new Map();
    for (const d of dirs) {
      const p = path.join(ROOT, d, "resources", name);
      if (!fs.existsSync(p)) continue;
      const h = md5(p);
      if (!groups.has(h)) groups.set(h, []);
      groups.get(h).push(d);
    }
    if (groups.size > 1) {
      const sorted = [...groups.values()].sort((a, b) => b.length - a.length);
      const ref = sorted[0][0];
      for (const g of sorted.slice(1)) fail(g.join("、"), `${name} 与多数副本不一致（多数版本在 ${ref}）`);
    }
  }
}

// 仓库卫生：根级遗留备份目录（未被 git 跟踪，仅本机脏，故按警告处理）
function checkHygiene() {
  for (const e of fs.readdirSync(ROOT)) {
    if (e.startsWith(".bak-")) warn(e, "根目录遗留 .bak- 备份目录，建议清理（备份滚动上限 3 份）");
  }
}

function main() {
  const dirs = skillDirs();
  dirs.forEach(checkSkill);
  checkGuides(dirs);
  checkHygiene();

  console.log(`\nSkillForge 自检：${dirs.length} 个技能目录\n`);
  if (errors.length) {
    console.log(`✗ 错误 ${errors.length} 项`);
    errors.forEach((e) => console.log("  ✗ " + e));
  }
  if (warnings.length) {
    console.log(`⚠ 警告 ${warnings.length} 项`);
    warnings.forEach((w) => console.log("  ⚠ " + w));
  }
  if (!errors.length && !warnings.length) console.log("✅ 全部通过");
  console.log("");
  process.exit(errors.length && !SOFT ? 1 : 0);
}

main();
