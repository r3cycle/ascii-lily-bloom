"use strict";

const canvas = document.querySelector("#bloom");
const ctx = canvas.getContext("2d", { alpha: false });
const scene = document.createElement("canvas");
const sceneCtx = scene.getContext("2d", { willReadFrequently: true });
const statusMessage = document.querySelector("#status");

const DESIGN_HEIGHT = 800;
const BOUQUET_WIDTH = 940;
const STEM_GROW_TIME = 2;
const BLOOM_TIME = 3.6;
const HOLD_TIME = 12;
const FADE_TIME = 2;
const BUTTERFLY_DELAY = 1;
const BUTTERFLY_FLIGHT = 4.8;
const BUTTERFLY_REST = 2.6;
const TOUCH_TIME = BUTTERFLY_DELAY + BUTTERFLY_FLIGHT;
const COLORS = {
  white: "#f6f8ff",
  blue: "#4084ff",
  sky: "#96cdff",
  navy: "#284296",
  orange: "#ff8c1e",
  green: "#4eb65c",
};
const BOUQUET = [
  [-20, 505, "open", 268, 78],
  [-60, 165, "open", 98, 50],
  [-125, 305, "open", 145, 68],
  [105, 312, "open", 42, 70],
  [-275, 360, "open", 196, 34],
  [285, 392, "half", -18, 36],
  [-205, 478, "open", 212, 70],
  [200, 490, "open", 322, 70],
  [-285, 205, "bud", 16, 0],
  [112, 175, "bud", 0, 0],
  [28, 222, "bud", -6, 0],
  [215, 262, "bud", -34, 0],
];
const BAYER = [
  [0, 8, 2, 10],
  [12, 4, 14, 6],
  [3, 11, 1, 9],
  [15, 7, 13, 5],
];
const randomBetween = (min, max) => min + Math.random() * (max - min);
const clamp = (value, min = 0, max = 1) => Math.min(max, Math.max(min, value));
const lerp = (a, b, amount) => a + (b - a) * amount;
const smoothstep = (value) => {
  const t = clamp(value);
  return t * t * (3 - 2 * t);
};
const easeOut = (value) => 1 - (1 - clamp(value)) ** 3;
const easeOutBack = (value) => {
  const t = clamp(value);
  return 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2;
};
const cubicPoint = (p0, p1, p2, p3, t) => {
  const inverse = 1 - t;
  return {
    x: inverse ** 3 * p0.x + 3 * inverse ** 2 * t * p1.x + 3 * inverse * t ** 2 * p2.x + t ** 3 * p3.x,
    y: inverse ** 3 * p0.y + 3 * inverse ** 2 * t * p1.y + 3 * inverse * t ** 2 * p2.y + t ** 3 * p3.y,
  };
};
const cubicTangent = (p0, p1, p2, p3, t) => ({
  x: 3 * (1 - t) ** 2 * (p1.x - p0.x) + 6 * (1 - t) * t * (p2.x - p1.x) + 3 * t ** 2 * (p3.x - p2.x),
  y: 3 * (1 - t) ** 2 * (p1.y - p0.y) + 6 * (1 - t) * t * (p2.y - p1.y) + 3 * t ** 2 * (p3.y - p2.y),
});

let width = 0;
let height = 0;
let pixelRatio = 1;
let layoutScale = 1;
let zoom = 1;
let gridStepX = 3.5;
let gridStepY = 3.25;
let gridColumns = 0;
let gridRows = 0;
let lastDots = new Uint8Array(0);
let lilies = [];
let sprigs = [];
let sparkles = [];
let cycleStarted = performance.now();
let cycleLength = 26;
let statusTimer;

function makeLily(definition, index, born, bloomAt, back) {
  const [x, y, kind, facing, tilt] = definition;
  const nLeaves = Math.floor(randomBetween(2, 4));
  const leaves = [];
  const firstSide = Math.random() < 0.5 ? -1 : 1;

  for (let i = 0; i < nLeaves; i += 1) {
    leaves.push({
      at: nLeaves === 1 ? randomBetween(0.45, 0.8) : lerp(0.36, 0.8, i / (nLeaves - 1)) + randomBetween(-0.04, 0.04),
      side: firstSide * (i % 2 === 0 ? 1 : -1),
      length: randomBetween(120, 180) * (1 - 0.35 * back),
      width: randomBetween(0.12, 0.15),
      angle: randomBetween(0.35, 0.75),
      droop: randomBetween(0.7, 1.5),
      phase: randomBetween(0, Math.PI * 2),
    });
  }

  const outward = Math.abs(x) > 40 ? Math.sign(x) : (Math.random() < 0.5 ? -1 : 1);
  leaves.push(
    { at: 0.84, side: outward, length: randomBetween(170, 220), width: 0.12, angle: 0.68, droop: 0.45, phase: Math.random() * 6.28 },
    { at: 0.9, side: -outward, length: randomBetween(135, 175), width: 0.11, angle: 0.72, droop: 0.5, phase: Math.random() * 6.28 },
  );

  return {
    x,
    y,
    kind,
    facing: facing * Math.PI / 180 + randomBetween(-0.05, 0.05),
    tilt: tilt * Math.PI / 180,
    born,
    bloomAt,
    back,
    index,
    style: Math.random() < 0.5 ? "white" : "blue",
    leaves,
    phase: randomBetween(0, Math.PI * 2),
    lengthFrac: Math.hypot(x, DESIGN_HEIGHT + 5 - y) / DESIGN_HEIGHT * randomBetween(0.985, 1.015),
    angle: Math.atan2(x, DESIGN_HEIGHT + 5 - y) + randomBetween(-0.01, 0.01),
    maxOpen: kind === "half" ? 0.55 : kind === "bud" ? 0 : 1,
    sway: randomBetween(0.8, 1.25),
    sprigAfter: index === 0 ? TOUCH_TIME + 1.2 : 0,
  };
}

function newCycle(now = performance.now()) {
  cycleStarted = now;
  const ys = BOUQUET.map((item) => item[1]);
  const top = Math.min(...ys);
  const low = Math.max(...ys);

  lilies = BOUQUET.map((item, index) => {
    const back = (low - item[1]) / Math.max(1, low - top);
    if (index === 0) {
      return makeLily(item, index, 0, TOUCH_TIME + BUTTERFLY_REST * 0.75, back);
    }

    const distance = Math.hypot(item[0] - BOUQUET[0][0], item[1] - BOUQUET[0][1]);
    const born = TOUCH_TIME + 0.3 + distance / 300;
    return makeLily(item, index, born, born + STEM_GROW_TIME, back);
  });

  const hosts = lilies.filter((lily) => lily.index !== 0);
  sprigs = Array.from({ length: 19 }, (_, index) => {
    const host = hosts[index % hosts.length];
    return {
      lily: host,
      at: randomBetween(index < 14 ? 0.55 : 0.42, index < 14 ? 0.9 : 0.56),
      side: Math.random() < 0.5 ? -1 : 1,
      length: randomBetween(72, 132),
      phase: Math.random() * 6.28,
      style: Math.random() < 0.5 ? "white" : "blue",
      delay: randomBetween(0.2, 1.3),
      count: Math.floor(randomBetween(4, 7)),
    };
  });

  cycleLength = Math.max(...lilies.map((lily) => lily.bloomAt + BLOOM_TIME)) + HOLD_TIME;
}

function resize() {
  const bounds = canvas.getBoundingClientRect();
  width = Math.max(1, bounds.width);
  height = Math.max(1, bounds.height);
  pixelRatio = Math.min(window.devicePixelRatio || 1, Math.sqrt(700000 / (width * height)));
  canvas.width = Math.max(1, Math.floor(width * pixelRatio));
  canvas.height = Math.max(1, Math.floor(height * pixelRatio));
  scene.width = canvas.width;
  scene.height = canvas.height;
  ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
  sceneCtx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);

  layoutScale = Math.min(width / BOUQUET_WIDTH, height / DESIGN_HEIGHT) * zoom;
  const dotScale = Math.max(1, layoutScale / 0.95);
  gridStepX = 3.5 * dotScale;
  gridStepY = 3.25 * dotScale;
  gridColumns = Math.ceil(width / gridStepX);
  gridRows = Math.ceil(height / gridStepY);
  lastDots = new Uint8Array(gridColumns * gridRows);

  sparkles = Array.from({ length: 90 }, () => ({
    x: randomBetween(0, width),
    y: randomBetween(0, height),
    speed: randomBetween(12, 40),
    phase: randomBetween(0, Math.PI * 2),
    size: Math.random() < 0.35 ? 1.3 : 0.8,
    color: ["#f6f8ff", "#4084ff", "#96cdff", "#ff8c1e"][Math.floor(Math.random() * 4)],
  }));
}

function wind(time) {
  const base = (Math.sin(time * 0.8) + 0.45 * Math.sin(time * 1.9 + 1.3) + 0.2 * Math.sin(time * 3.7 + 0.4)) / 1.65;
  const gust = Math.max(0, Math.sin(time * 0.31 + 1)) ** 6 * 1.2;
  return base + gust;
}

function stemCurve(lily, time, root) {
  const age = Math.max(0, time - lily.born);
  const growth = easeOut(age / STEM_GROW_TIME);
  const length = lily.lengthFrac * DESIGN_HEIGHT;
  const reach = lily.lengthFrac / 0.6;
  const push = 26 * reach * (0.75 * wind(time - 0.3 * lily.angle) + 0.25 * Math.sin(time * lily.sway * 1.6 + lily.phase));
  const sway = push * 0.6 + 8 * (1 - growth) * Math.sin(age * 6 + lily.phase);
  const target = {
    x: lily.x + sway,
    y: lily.y + Math.abs(sway) * 0.2,
  };
  const p0 = root;
  const p1 = { x: lily.angle * 16, y: root.y - 20 };
  const p2 = { x: lily.angle * 12 + push * 0.35, y: root.y - 110 };
  return { age, growth, p0, p1, p2, p3: target, root };
}

function drawBackground(time, dt) {
  sceneCtx.fillStyle = "#03060a";
  sceneCtx.fillRect(0, 0, width, height);
  for (const sparkle of sparkles) {
    sparkle.y -= sparkle.speed * dt;
    if (sparkle.y < -4) {
      sparkle.y = height + 4;
      sparkle.x = Math.random() * width;
    }
    const twinkle = 0.5 + 0.5 * Math.sin(time * 3 + sparkle.phase);
    sceneCtx.globalAlpha = 0.2 + twinkle * 0.65;
    sceneCtx.fillStyle = sparkle.color;
    sceneCtx.beginPath();
    sceneCtx.arc(sparkle.x + 8 * Math.sin(time * 0.8 + sparkle.phase), sparkle.y, sparkle.size, 0, Math.PI * 2);
    sceneCtx.fill();
    if (sparkle.size > 1 && twinkle > 0.6) {
      sceneCtx.globalAlpha *= 0.6;
      sceneCtx.fillRect(sparkle.x - 3, sparkle.y - 0.5, 6, 1);
      sceneCtx.fillRect(sparkle.x - 0.5, sparkle.y - 3, 1, 6);
    }
  }
  sceneCtx.globalAlpha = 1;
}

function drawLeaf(lily, leaf, curve, time) {
  if (curve.growth < leaf.at) return;
  const sproutTime = STEM_GROW_TIME * (1 - (1 - Math.min(leaf.at, 0.999)) ** (1 / 3));
  const unfurl = easeOut((curve.age - sproutTime) / 1.3);
  if (unfurl < 0.015) return;

  const base = cubicPoint(curve.p0, curve.p1, curve.p2, curve.p3, leaf.at);
  const tangent = cubicTangent(curve.p0, curve.p1, curve.p2, curve.p3, leaf.at);
  const heading = Math.atan2(-tangent.y, tangent.x);
  const angle = heading - leaf.side * (leaf.angle + leaf.droop * unfurl) + 0.08 * wind(time + leaf.phase);
  const length = leaf.length * (0.25 + 0.75 * unfurl);
  const tip = { x: base.x + Math.cos(angle) * length, y: base.y - Math.sin(angle) * length };
  const nx = Math.sin(angle);
  const ny = Math.cos(angle);
  const broad = length * leaf.width * unfurl;
  const middle = { x: lerp(base.x, tip.x, 0.52), y: lerp(base.y, tip.y, 0.52) };

  sceneCtx.save();
  sceneCtx.globalAlpha = 0.82;
  sceneCtx.beginPath();
  sceneCtx.moveTo(base.x, base.y);
  sceneCtx.quadraticCurveTo(middle.x + nx * broad, middle.y + ny * broad, tip.x, tip.y);
  sceneCtx.quadraticCurveTo(middle.x - nx * broad * 0.65, middle.y - ny * broad * 0.65, base.x, base.y);
  const gradient = sceneCtx.createLinearGradient(base.x, base.y, tip.x, tip.y);
  gradient.addColorStop(0, "#287846");
  gradient.addColorStop(0.48, "#62cc79");
  gradient.addColorStop(1, "#36864f");
  sceneCtx.fillStyle = gradient;
  sceneCtx.fill();

  sceneCtx.beginPath();
  sceneCtx.moveTo(base.x + nx * broad * 0.05, base.y + ny * broad * 0.05);
  sceneCtx.quadraticCurveTo(middle.x, middle.y, tip.x, tip.y);
  sceneCtx.strokeStyle = "rgba(165, 244, 173, 0.72)";
  sceneCtx.lineWidth = Math.max(0.8, layoutScale * 1.1);
  sceneCtx.stroke();
  sceneCtx.restore();
}

function drawStem(lily, time, fade, root) {
  if (time < lily.born) return null;
  const curve = stemCurve(lily, time, root);
  if (curve.growth <= 0.001) return curve;

  const segments = Math.max(2, Math.ceil(28 * curve.growth));
  sceneCtx.save();
  sceneCtx.lineCap = "round";
  sceneCtx.lineJoin = "round";
  for (let i = 1; i <= segments; i += 1) {
    const start = curve.growth * (i - 1) / segments;
    const end = curve.growth * i / segments;
    const from = cubicPoint(curve.p0, curve.p1, curve.p2, curve.p3, start);
    const to = cubicPoint(curve.p0, curve.p1, curve.p2, curve.p3, end);
    const widthAt = 9 * (1 - 0.52 * end) * (1 - lily.back * 0.1);
    sceneCtx.globalAlpha = fade * (1 - lily.back * 0.12);
    sceneCtx.strokeStyle = i % 4 === 0 ? "#a4e77d" : "#4eb65c";
    sceneCtx.lineWidth = Math.max(1.4, widthAt);
    sceneCtx.beginPath();
    sceneCtx.moveTo(from.x, from.y);
    sceneCtx.lineTo(to.x, to.y);
    sceneCtx.stroke();
  }
  sceneCtx.restore();

  for (const leaf of lily.leaves) drawLeaf(lily, leaf, curve, time);
  drawHostSprigs(lily, curve, time, fade);
  return curve;
}

function drawHostSprigs(lily, curve, time, fade) {
  for (const sprig of sprigs) {
    if (sprig.lily !== lily || curve.growth < sprig.at) continue;
    const age = time - lily.born - 0.7 - sprig.delay;
    const growth = easeOut(age / 1.2);
    if (growth <= 0) continue;
    const base = cubicPoint(curve.p0, curve.p1, curve.p2, curve.p3, sprig.at);
    const tangent = cubicTangent(curve.p0, curve.p1, curve.p2, curve.p3, sprig.at);
    const heading = Math.atan2(-tangent.y, tangent.x) - sprig.side * 0.7;
    const length = sprig.length * growth;
    const tip = {
      x: base.x + Math.cos(heading) * length,
      y: base.y - Math.sin(heading) * length + Math.sin(time + sprig.phase) * 3,
    };

    sceneCtx.save();
    sceneCtx.globalAlpha = fade * 0.8;
    sceneCtx.strokeStyle = "#54a96a";
    sceneCtx.lineWidth = 2.2;
    sceneCtx.beginPath();
    sceneCtx.moveTo(base.x, base.y);
    sceneCtx.quadraticCurveTo((base.x + tip.x) / 2 + sprig.side * 10, (base.y + tip.y) / 2, tip.x, tip.y);
    sceneCtx.stroke();

    for (let i = 0; i < sprig.count; i += 1) {
      const progress = 0.46 + i / (sprig.count - 1) * 0.52;
      const p = {
        x: lerp(base.x, tip.x, progress),
        y: lerp(base.y, tip.y, progress),
      };
      const branchSide = i % 2 === 0 ? 1 : -1;
      const flowerX = p.x + Math.cos(heading - branchSide * 0.8) * (i === sprig.count - 1 ? 0 : 18);
      const flowerY = p.y - Math.sin(heading - branchSide * 0.8) * (i === sprig.count - 1 ? 0 : 18);
      drawTinyFlower(flowerX, flowerY, 5 + (i % 3), sprig.style, time + sprig.phase + i, fade * 0.85);
    }
    sceneCtx.restore();
  }
}

function drawTinyFlower(x, y, size, style, time, fade) {
  sceneCtx.save();
  sceneCtx.translate(x, y);
  sceneCtx.rotate(time * 0.07);
  sceneCtx.globalAlpha = fade;
  sceneCtx.fillStyle = style === "blue" ? COLORS.blue : COLORS.white;
  for (let i = 0; i < 5; i += 1) {
    sceneCtx.save();
    sceneCtx.rotate(i * Math.PI * 2 / 5);
    sceneCtx.beginPath();
    sceneCtx.ellipse(size * 0.52, 0, size * 0.55, size * 0.25, 0, 0, Math.PI * 2);
    sceneCtx.fill();
    sceneCtx.restore();
  }
  sceneCtx.fillStyle = COLORS.orange;
  sceneCtx.beginPath();
  sceneCtx.arc(0, 0, Math.max(1.2, size * 0.16), 0, Math.PI * 2);
  sceneCtx.fill();
  sceneCtx.restore();
}

function drawBud(x, y, angle, scale, style, fade) {
  sceneCtx.save();
  sceneCtx.translate(x, y);
  sceneCtx.rotate(-angle);
  sceneCtx.globalAlpha = fade;
  sceneCtx.beginPath();
  sceneCtx.moveTo(-scale * 0.16, 2);
  sceneCtx.bezierCurveTo(-scale * 0.22, -scale * 0.28, -scale * 0.08, -scale * 0.76, 0, -scale);
  sceneCtx.bezierCurveTo(scale * 0.16, -scale * 0.74, scale * 0.28, -scale * 0.3, scale * 0.16, 2);
  sceneCtx.quadraticCurveTo(0, scale * 0.1, -scale * 0.16, 2);
  const gradient = sceneCtx.createLinearGradient(0, 0, 0, -scale);
  gradient.addColorStop(0, "#4eb65c");
  gradient.addColorStop(0.28, style === "blue" ? "#4084ff" : "#739bd7");
  gradient.addColorStop(0.72, style === "blue" ? "#78b4ff" : "#f6f8ff");
  gradient.addColorStop(1, "#f6f8ff");
  sceneCtx.fillStyle = gradient;
  sceneCtx.fill();
  sceneCtx.strokeStyle = "rgba(230, 245, 255, 0.85)";
  sceneCtx.lineWidth = Math.max(1, scale * 0.035);
  sceneCtx.stroke();
  sceneCtx.restore();
}

function drawPetal(length, widthAt, style, inner, phase, time, fade) {
  sceneCtx.save();
  sceneCtx.rotate(phase);
  const width = widthAt * (inner ? 1.08 : 0.92);
  sceneCtx.globalAlpha = fade;
  sceneCtx.beginPath();
  sceneCtx.moveTo(0, -2);
  sceneCtx.bezierCurveTo(length * 0.18, -width * 0.82, length * 0.42, -width, length * 0.72, -width * 0.42);
  sceneCtx.quadraticCurveTo(length * 0.94, -width * 0.12, length, 0);
  sceneCtx.quadraticCurveTo(length * 0.94, width * 0.14, length * 0.72, width * 0.42);
  sceneCtx.bezierCurveTo(length * 0.42, width, length * 0.16, width * 0.78, 0, 2);
  sceneCtx.closePath();

  const gradient = sceneCtx.createLinearGradient(0, 0, length, 0);
  if (style === "blue") {
    gradient.addColorStop(0, "#f6f8ff");
    gradient.addColorStop(0.24, "#a9d2ff");
    gradient.addColorStop(0.72, "#4084ff");
    gradient.addColorStop(1, "#dcecff");
  } else {
    gradient.addColorStop(0, "#eff7ff");
    gradient.addColorStop(0.46, "#ffffff");
    gradient.addColorStop(0.78, "#d8eaff");
    gradient.addColorStop(1, "#8bbfff");
  }
  sceneCtx.fillStyle = gradient;
  sceneCtx.fill();
  sceneCtx.strokeStyle = "rgba(40, 66, 150, 0.58)";
  sceneCtx.lineWidth = Math.max(0.8, width * 0.045);
  sceneCtx.stroke();

  sceneCtx.beginPath();
  sceneCtx.moveTo(length * 0.08, 0);
  sceneCtx.quadraticCurveTo(length * 0.45, Math.sin(time * 1.6 + phase) * width * 0.04, length * 0.9, 0);
  sceneCtx.strokeStyle = style === "blue" ? "rgba(246, 248, 255, 0.8)" : "rgba(64, 132, 255, 0.66)";
  sceneCtx.lineWidth = Math.max(0.7, width * 0.025);
  sceneCtx.stroke();

  if (style === "white" && !inner) {
    for (let i = 0; i < 7; i += 1) {
      const spotX = length * (0.15 + i * 0.055);
      const spotY = (i % 2 ? -1 : 1) * width * (0.11 + (i % 3) * 0.08);
      sceneCtx.fillStyle = "rgba(40, 66, 150, 0.78)";
      sceneCtx.beginPath();
      sceneCtx.arc(spotX, spotY, Math.max(0.8, width * 0.025), 0, Math.PI * 2);
      sceneCtx.fill();
    }
  }
  sceneCtx.restore();
}

function drawStamens(progress, time, scale) {
  if (progress < 0.28) return;
  const spread = smoothstep((progress - 0.22) / 0.6);
  sceneCtx.save();
  sceneCtx.globalAlpha = spread;
  sceneCtx.lineWidth = Math.max(1, scale * 0.014);
  for (let i = 0; i < 6; i += 1) {
    const angle = i * Math.PI / 3 + Math.PI / 6;
    const length = scale * (0.29 + spread * 0.2);
    const sway = Math.sin(time * 1.4 + i * 1.7) * scale * 0.025;
    const x = Math.cos(angle) * length;
    const y = Math.sin(angle) * length + sway;
    sceneCtx.beginPath();
    sceneCtx.moveTo(0, 0);
    sceneCtx.quadraticCurveTo(x * 0.55, y * 0.72, x, y);
    sceneCtx.strokeStyle = COLORS.sky;
    sceneCtx.stroke();
    sceneCtx.fillStyle = COLORS.orange;
    sceneCtx.beginPath();
    sceneCtx.ellipse(x, y, scale * 0.04, scale * 0.022, angle, 0, Math.PI * 2);
    sceneCtx.fill();
  }
  sceneCtx.strokeStyle = "#ffffff";
  sceneCtx.lineWidth = Math.max(1, scale * 0.018);
  sceneCtx.beginPath();
  sceneCtx.moveTo(0, 0);
  sceneCtx.quadraticCurveTo(scale * 0.035, -scale * 0.31, scale * 0.05, -scale * 0.52);
  sceneCtx.stroke();
  sceneCtx.fillStyle = "#ffffff";
  sceneCtx.beginPath();
  sceneCtx.arc(scale * 0.05, -scale * 0.52, scale * 0.04, 0, Math.PI * 2);
  sceneCtx.fill();
  sceneCtx.restore();
}

function drawFlower(lily, curve, time, fade) {
  const age = time - lily.born;
  if (!curve || age < 0.9) return null;
  const bloom = clamp((time - lily.bloomAt) / BLOOM_TIME, 0, lily.maxOpen);
  const alpha = clamp((age - 0.9) / 0.6) * fade;
  const tip = cubicPoint(curve.p0, curve.p1, curve.p2, curve.p3, 1);
  const tangent = cubicTangent(curve.p0, curve.p1, curve.p2, curve.p3, 1);
  const stemAngle = Math.atan2(-tangent.y, tangent.x);
  const direction = stemAngle + (lily.facing - stemAngle) * smoothstep(bloom / Math.max(lily.maxOpen, 0.001));
  const sway = 0.07 * Math.sin(time * 0.83 * lily.sway + lily.phase) + Math.sin(time * 1.7 + lily.phase) * 0.035;
  const center = { x: tip.x, y: tip.y };
  const grown = lily.kind === "bud"
    ? 0.3 + 0.7 * easeOut(age / 3.4)
    : 0.25 + 0.55 * easeOut(age / 2.4) + 0.2 * smoothstep(bloom / Math.max(lily.maxOpen, 0.001));
  const scale = 158 * grown * (1 - lily.back * 0.12) * (1 + 0.012 * Math.sin(time * 2 + lily.phase));
  const facing = direction + sway;

  if (bloom < 0.06 || lily.kind === "bud") {
    drawBud(center.x, center.y, stemAngle + 0.25, scale * 0.72, lily.style || (lily.index % 2 ? "white" : "blue"), alpha);
    if (bloom < 0.08) return { x: center.x, y: center.y - scale * 0.7 };
  }

  sceneCtx.save();
  sceneCtx.translate(center.x, center.y);
  sceneCtx.rotate(-facing);
  const openness = easeOutBack(bloom / Math.max(lily.maxOpen, 0.001));
  const openLength = scale * (0.15 + 0.83 * clamp(openness));
  const openWidth = scale * (0.12 + 0.08 * clamp(openness));

  for (let petal = 0; petal < 6; petal += 1) {
    const inner = petal % 2 === 1;
    const flutter = Math.sin(time * 1.6 * lily.sway + lily.phase + petal) * 0.035;
    const length = openLength * (inner ? 1 : 0.96) * (1 + flutter);
    drawPetal(length, openWidth, lily.style || "white", inner, petal * Math.PI / 3 + lily.phase * 0.03, time, alpha);
  }
  drawStamens(bloom, time, scale);
  sceneCtx.restore();

  return {
    x: center.x + Math.cos(facing) * scale,
    y: center.y - Math.sin(facing) * scale,
    center,
    scale,
  };
}

function drawSpiral(x, y, age, scale, count, fade, seed = 0) {
  const grow = easeOut(age / 0.95);
  if (grow <= 0 || age > 4.4) return;
  const dissolve = smoothstep((age - 2.5) / 1.8);
  sceneCtx.save();
  sceneCtx.globalAlpha = fade * (1 - dissolve);
  for (let tendril = 0; tendril < count; tendril += 1) {
    const start = tendril / count * Math.PI * 2 + seed;
    const points = Math.floor(52 * grow);
    sceneCtx.beginPath();
    for (let i = 0; i <= points; i += 1) {
      const t = i / 52;
      const angle = start + t * 7.2 + Math.sin(age + seed) * (1 - t) * 0.2;
      const radius = (8 + 115 * t) * scale;
      const px = x + Math.cos(angle) * radius;
      const py = y - Math.sin(angle) * radius;
      if (i === 0) sceneCtx.moveTo(px, py);
      else sceneCtx.lineTo(px, py);
    }
    sceneCtx.strokeStyle = tendril % 2 ? COLORS.sky : "#dcecff";
    sceneCtx.lineWidth = tendril % 3 === 0 ? 2.2 : 1.3;
    sceneCtx.setLineDash([2.5, 4]);
    sceneCtx.stroke();
  }
  sceneCtx.setLineDash([]);
  sceneCtx.restore();
}

function butterflyPosition(time, heroTip) {
  const perch = { x: heroTip.x + 4, y: heroTip.y - 25 };
  const land = TOUCH_TIME;
  if (time < land) {
    const progress = clamp((time - BUTTERFLY_DELAY) / (land - BUTTERFLY_DELAY));
    const eased = smoothstep(progress);
    const start = { x: width / (2 * layoutScale) + 100, y: 190 };
    const control1 = { x: width / (2 * layoutScale) * 0.72, y: 35 };
    const control2 = { x: perch.x + 230, y: perch.y - 170 };
    return { point: cubicPoint(start, control1, control2, perch, eased), mode: "flight" };
  }
  if (time < land + BUTTERFLY_REST) return { point: perch, mode: "rest" };

  const wanderTime = time - land - BUTTERFLY_REST;
  const cx = 0;
  const cy = 390;
  const point = {
    x: cx + Math.sin(wanderTime * 0.53) * 350,
    y: cy + Math.cos(wanderTime * 0.78) * 165,
  };
  const leaveAt = cycleLength - 2;
  const leave = smoothstep((time - leaveAt) / 2.5);
  return {
    point: {
      x: lerp(point.x, -width / (2 * layoutScale) - 120, leave),
      y: lerp(point.y, -100, leave),
    },
    mode: "wander",
  };
}

function drawButterfly(x, y, heading, time, mode, fade) {
  const flap = mode === "rest" ? 0.18 + Math.sin(time * 2) * 0.08 : 0.42 + Math.abs(Math.sin(time * 3.4)) * 0.5;
  sceneCtx.save();
  sceneCtx.translate(x, y);
  sceneCtx.rotate(heading + Math.PI / 2);

  for (const side of [-1, 1]) {
    for (const hind of [true, false]) {
      sceneCtx.save();
      sceneCtx.scale(side * flap, 1);
      const reach = hind ? 29 : 39;
      const rise = hind ? 7 : -12;
      sceneCtx.globalAlpha = fade * 0.9;
      sceneCtx.beginPath();
      sceneCtx.moveTo(0, 0);
      sceneCtx.bezierCurveTo(reach * 0.26, rise - 18, reach * 0.73, rise - 26, reach, rise - 8);
      sceneCtx.quadraticCurveTo(reach * 0.92, rise + 7, reach * 0.53, rise + 5);
      sceneCtx.quadraticCurveTo(reach * 0.24, rise + 13, 0, 0);
      sceneCtx.closePath();
      const wing = sceneCtx.createLinearGradient(0, rise - 26, reach, rise + 8);
      wing.addColorStop(0, "#9ed5ff");
      wing.addColorStop(0.42, "#4084ff");
      wing.addColorStop(1, "#284296");
      sceneCtx.fillStyle = wing;
      sceneCtx.fill();
      sceneCtx.strokeStyle = "#d9efff";
      sceneCtx.lineWidth = 1.4;
      sceneCtx.stroke();
      sceneCtx.beginPath();
      sceneCtx.moveTo(2, 0);
      sceneCtx.quadraticCurveTo(reach * 0.42, rise - 4, reach * 0.9, rise - 9);
      sceneCtx.strokeStyle = "rgba(20, 49, 119, 0.88)";
      sceneCtx.lineWidth = 1;
      sceneCtx.stroke();
      for (let spot = 0; spot < 3; spot += 1) {
        sceneCtx.fillStyle = "#bde3ff";
        sceneCtx.beginPath();
        sceneCtx.arc(reach * (0.58 + spot * 0.1), rise - 10 + spot * 2, 1.5, 0, Math.PI * 2);
        sceneCtx.fill();
      }
      sceneCtx.restore();
    }
  }

  sceneCtx.globalAlpha = fade;
  sceneCtx.fillStyle = "#203b7d";
  sceneCtx.beginPath();
  sceneCtx.ellipse(0, 2, 3, 15, 0, 0, Math.PI * 2);
  sceneCtx.fill();
  sceneCtx.fillStyle = "#a9d8ff";
  sceneCtx.beginPath();
  sceneCtx.arc(0, -12, 3.5, 0, Math.PI * 2);
  sceneCtx.fill();
  sceneCtx.strokeStyle = "#c5e4ff";
  sceneCtx.lineWidth = 1;
  for (const side of [-1, 1]) {
    sceneCtx.beginPath();
    sceneCtx.moveTo(side * 1.2, -13);
    sceneCtx.quadraticCurveTo(side * 5, -23, side * 9, -24);
    sceneCtx.stroke();
    sceneCtx.fillStyle = "#ffffff";
    sceneCtx.beginPath();
    sceneCtx.arc(side * 9, -24, 1.3, 0, Math.PI * 2);
    sceneCtx.fill();
  }
  sceneCtx.restore();
}

function drawMagic(time, heroTip, fade) {
  const touchAge = time - TOUCH_TIME;
  if (touchAge >= 0 && touchAge < 4.4) {
    drawSpiral(heroTip.x, heroTip.y, touchAge, 0.85, 7, fade, 0.4);
    if (touchAge < 1.8) {
      for (let i = 0; i < 60; i += 1) {
        const angle = i * 2.399;
        const speed = 55 + (i * 37 % 200);
        const distance = speed * touchAge;
        const twinkle = 0.4 + 0.6 * Math.sin(time * 9 + i * 1.7);
        sceneCtx.globalAlpha = fade * clamp(1 - touchAge / 1.8) * twinkle;
        sceneCtx.fillStyle = [COLORS.white, COLORS.sky, COLORS.blue, COLORS.orange][i % 4];
        sceneCtx.beginPath();
        sceneCtx.arc(heroTip.x + Math.cos(angle) * distance, heroTip.y - Math.sin(angle) * distance, i % 5 === 0 ? 2 : 1.2, 0, Math.PI * 2);
        sceneCtx.fill();
      }
      sceneCtx.globalAlpha = 1;
    }
  }

  for (const lily of lilies) {
    const age = time - lily.bloomAt;
    if (age >= 0 && age < 3.8 && lily.kind !== "bud") {
      drawSpiral(lily.x, lily.y, age - 0.6, 0.42, 3, fade * 0.72, lily.phase);
    }
  }
}

function renderScene(time, dt, fade) {
  drawBackground(time, dt);
  const scale = Math.min(width / BOUQUET_WIDTH, height / DESIGN_HEIGHT) * zoom;
  const offsetY = (height - DESIGN_HEIGHT * scale) / 2;
  const root = { x: 0, y: DESIGN_HEIGHT + 5 };
  let heroTip = { x: lilies[0].x, y: lilies[0].y };
  const flowerTips = [];
  const stems = new Map();

  sceneCtx.save();
  sceneCtx.translate(width / 2, offsetY);
  sceneCtx.scale(scale, scale);

  const sorted = [...lilies].sort((a, b) => a.back - b.back);
  for (const lily of sorted) {
    const curve = drawStem(lily, time, fade, root);
    stems.set(lily, curve);
  }

  for (const lily of sorted.sort((a, b) => a.y - b.y)) {
    const flower = drawFlower(lily, stems.get(lily), time, fade);
    if (flower) {
      flowerTips.push({ lily, flower });
      if (lily.index === 0) heroTip = flower.center || flower;
    }
  }

  drawMagic(time, heroTip, fade);
  const butterfly = butterflyPosition(time, heroTip);
  const previous = butterflyPosition(Math.max(0, time - 0.04), heroTip).point;
  const heading = Math.atan2(butterfly.point.y - previous.y, butterfly.point.x - previous.x);
  if (time > BUTTERFLY_DELAY) {
    drawButterfly(butterfly.point.x, butterfly.point.y, heading, time, butterfly.mode, fade);
  }
  sceneCtx.restore();
}

function rasterize() {
  const image = sceneCtx.getImageData(0, 0, scene.width, scene.height);
  const data = image.data;
  gridColumns = Math.ceil(width / gridStepX);
  gridRows = Math.ceil(height / gridStepY);
  lastDots = new Uint8Array(gridColumns * gridRows);

  ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
  ctx.fillStyle = "#03060a";
  ctx.fillRect(0, 0, width, height);

  for (let row = 0; row < gridRows; row += 1) {
    const y = Math.min(scene.height - 1, Math.floor((row + 0.5) * gridStepY * pixelRatio));
    for (let col = 0; col < gridColumns; col += 1) {
      const x = Math.min(scene.width - 1, Math.floor((col + 0.5) * gridStepX * pixelRatio));
      const offset = (y * scene.width + x) * 4;
      const alpha = data[offset + 3] / 255;
      if (alpha < 0.08) continue;
      const red = data[offset];
      const green = data[offset + 1];
      const blue = data[offset + 2];
      if (red + green + blue < 40) continue;
      const brightness = alpha * (0.3 + 0.7 * (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255);
      const threshold = 0.12 + ((BAYER[row % 4][col % 4] + 0.5) / 16) * 0.55;
      if (brightness < threshold) continue;

      lastDots[row * gridColumns + col] = 1;
      const dim = 0.55 + brightness * 0.45;
      ctx.fillStyle = `rgb(${Math.round(red * dim)}, ${Math.round(green * dim)}, ${Math.round(blue * dim)})`;
      ctx.beginPath();
      ctx.arc((col + 0.5) * gridStepX, (row + 0.5) * gridStepY, Math.max(0.8, gridStepX * 0.29), 0, Math.PI * 2);
      ctx.fill();
    }
  }
}

function frame(now) {
  let time = (now - cycleStarted) / 1000;
  if (time > cycleLength + FADE_TIME) {
    newCycle(now);
    time = 0;
  }
  const fade = 1 - smoothstep((time - cycleLength) / FADE_TIME);
  const dt = Math.min(0.05, Math.max(0, (now - (frame.lastTime || now)) / 1000));
  frame.lastTime = now;

  renderScene(time, dt, fade);
  rasterize();
  requestAnimationFrame(frame);
}

function saveScreenshot() {
  canvas.toBlob((blob) => {
    if (!blob) {
      showStatus("Couldn't create the screenshot.");
      return;
    }
    download(blob, `lily_${new Date().toISOString().replace(/[:.]/g, "-")}.png`);
    showStatus("Screenshot saved.");
  }, "image/png");
}

function brailleText() {
  const bits = [
    [0x01, 0x08],
    [0x02, 0x10],
    [0x04, 0x20],
    [0x40, 0x80],
  ];
  const lines = [];
  for (let row = 0; row + 3 < gridRows; row += 4) {
    let line = "";
    for (let col = 0; col + 1 < gridColumns; col += 2) {
      let value = 0;
      for (let y = 0; y < 4; y += 1) {
        for (let x = 0; x < 2; x += 1) {
          if (lastDots[(row + y) * gridColumns + col + x]) value |= bits[y][x];
        }
      }
      line += String.fromCodePoint(0x2800 + value);
    }
    lines.push(line.replace(/⠀+$/u, ""));
  }

  while (lines.length && !lines[0]) lines.shift();
  while (lines.length && !lines[lines.length - 1]) lines.pop();
  const indent = lines.length ? Math.min(...lines.filter(Boolean).map((line) => line.match(/^⠀*/u)[0].length)) : 0;
  return `${lines.map((line) => line.slice(indent)).join("\n")}\n`;
}

function download(blob, filename) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function saveBraille() {
  const text = brailleText();
  download(new Blob([text], { type: "text/plain;charset=utf-8" }), `lily_${new Date().toISOString().replace(/[:.]/g, "-")}.txt`);
  showStatus("Braille text saved.");
}

function showStatus(message) {
  statusMessage.textContent = message;
  statusMessage.classList.add("is-visible");
  clearTimeout(statusTimer);
  statusTimer = setTimeout(() => statusMessage.classList.remove("is-visible"), 2200);
}

async function toggleFullscreen() {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch {
    showStatus("Fullscreen isn't available in this browser.");
  }
}

document.querySelector("#restart").addEventListener("click", () => newCycle());
document.querySelector("#fullscreen").addEventListener("click", toggleFullscreen);
document.querySelector("#screenshot").addEventListener("click", saveScreenshot);
document.querySelector("#braille").addEventListener("click", saveBraille);

document.addEventListener("fullscreenchange", () => {
  const button = document.querySelector("#fullscreen");
  const isFullscreen = Boolean(document.fullscreenElement);
  button.setAttribute("aria-label", isFullscreen ? "Exit fullscreen" : "Enter fullscreen");
  button.title = isFullscreen ? "Exit fullscreen (F)" : "Fullscreen (F)";
  resize();
});

document.addEventListener("keydown", (event) => {
  const activeTag = document.activeElement?.tagName;
  if (activeTag === "INPUT" || activeTag === "TEXTAREA") return;
  if (event.code === "Space") {
    event.preventDefault();
    newCycle();
  } else if (event.key.toLowerCase() === "f" || event.key === "F11") {
    event.preventDefault();
    toggleFullscreen();
  } else if (event.key.toLowerCase() === "s") {
    saveScreenshot();
  } else if (event.key.toLowerCase() === "t") {
    saveBraille();
  } else if (event.key === "+" || event.key === "=") {
    zoom = Math.min(1.5, zoom * 1.12);
    resize();
  } else if (event.key === "-") {
    zoom = Math.max(0.75, zoom / 1.12);
    resize();
  } else if (event.key === "Escape" && document.fullscreenElement) {
    document.exitFullscreen();
  }
});

const resizeObserver = new ResizeObserver(resize);
resizeObserver.observe(canvas);
newCycle();
resize();
requestAnimationFrame(frame);
