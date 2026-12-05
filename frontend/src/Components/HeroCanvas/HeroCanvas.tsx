import { useEffect, useRef } from "react";

interface CorRGB {
  r: number;
  g: number;
  b: number;
}

const TEAL: CorRGB = { r: 0, g: 168, b: 157 };
const GOLD: CorRGB = { r: 232, g: 168, b: 48 };
const WHITE: CorRGB = { r: 255, g: 255, b: 255 };

const LABELS = [
  { txt: "R$ 2,79 bi", sub: "CFEM da região em 2025" },
  { txt: "R$ 1,25 bi", sub: "Canaã dos Carajás em 2025" },
  { txt: "R$ 1,10 bi", sub: "Parauapebas em 2025" },
  { txt: "60%", sub: "cota do município produtor" },
  { txt: "15%", sub: "Governo do Pará" },
  { txt: "15%", sub: "municípios afetados" },
  { txt: "10%", sub: "União" },
  { txt: "12", sub: "municípios na região" },
];

function rgba(c: CorRGB, a: number): string {
  return `rgba(${c.r},${c.g},${c.b},${a})`;
}

export function HeroCanvas() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let W = 0;
    let H = 0;
    let t = 0;
    let rafId = 0;

    class Particle {
      x = 0;
      y = 0;
      r = 1;
      vx = 0;
      vy = 0;
      color: CorRGB = TEAL;
      life = 300;
      age = 0;

      constructor() {
        this.reset(true);
      }

      reset(init: boolean) {
        this.x = Math.random() * W;
        this.y = init ? Math.random() * H : H + 4;
        this.r = Math.random() * 2 + 0.5;
        this.vx = (Math.random() - 0.5) * 0.22;
        this.vy = -(Math.random() * 0.22 + 0.05);
        this.color = Math.random() > 0.55 ? GOLD : TEAL;
        this.life = 300 + Math.random() * 300;
        this.age = init ? Math.floor(Math.random() * 400) : 0;
      }

      update() {
        this.x += this.vx;
        this.y += this.vy;
        this.age++;
        if (this.age > this.life || this.y < -10) this.reset(false);
      }

      draw(c: CanvasRenderingContext2D) {
        const fade = Math.min(1, Math.min(this.age / 40, (this.life - this.age) / 40));
        c.beginPath();
        c.arc(this.x, this.y, this.r, 0, Math.PI * 2);
        c.fillStyle = rgba(this.color, 0.18 * fade);
        c.fill();
      }
    }

    class Node {
      x = 0;
      y = 0;
      vx = 0;
      vy = 0;
      r = 2;
      color: CorRGB = TEAL;
      pulse = 0;

      constructor() {
        this.reset();
      }

      reset() {
        this.x = Math.random() * W;
        this.y = Math.random() * H;
        this.vx = (Math.random() - 0.5) * 0.1;
        this.vy = (Math.random() - 0.5) * 0.1;
        this.r = Math.random() * 2 + 1.5;
        this.color = Math.random() > 0.5 ? TEAL : GOLD;
        this.pulse = Math.random() * Math.PI * 2;
      }

      update() {
        this.x += this.vx;
        this.y += this.vy;
        this.pulse += 0.03;
        if (this.x < 0 || this.x > W) this.vx *= -1;
        if (this.y < 0 || this.y > H) this.vy *= -1;
      }

      draw(c: CanvasRenderingContext2D) {
        const pr = this.r + Math.sin(this.pulse) * 1.2;
        c.beginPath();
        c.arc(this.x, this.y, pr * 3, 0, Math.PI * 2);
        c.strokeStyle = rgba(this.color, 0.25);
        c.lineWidth = 1;
        c.stroke();
        c.beginPath();
        c.arc(this.x, this.y, pr, 0, Math.PI * 2);
        c.fillStyle = rgba(this.color, 0.7);
        c.fill();
      }
    }

    class FloatNum {
      i: number;
      x = 0;
      y = 0;
      vy = 0;
      life = 280;
      age = 0;
      txt = "";
      sub = "";
      col: CorRGB = WHITE;

      constructor(i: number) {
        this.i = i;
        this.reset(true);
      }

      reset(init: boolean) {
        this.x = W * 0.06 + Math.random() * W * 0.88;
        this.y = init ? Math.random() * H : H * 0.9 + Math.random() * 50;
        this.vy = -(0.1 + Math.random() * 0.11);
        this.life = 280 + Math.random() * 200;
        this.age = init ? Math.floor(Math.random() * 350) : 0;
        const d = LABELS[this.i % LABELS.length];
        this.txt = d.txt;
        this.sub = d.sub;
        this.col = this.i % 3 === 1 ? GOLD : WHITE;
      }

      update() {
        this.age++;
        this.y += this.vy;
        if (this.age > this.life) this.reset(false);
      }

      draw(c: CanvasRenderingContext2D) {
        const fade = Math.min(1, Math.min(this.age / 50, (this.life - this.age) / 50));
        if (fade < 0.01) return;
        c.save();
        c.globalAlpha = fade * 0.75;
        c.font = "700 16px Plus Jakarta Sans,sans-serif";
        c.fillStyle = rgba(this.col, 1);
        c.fillText(this.txt, this.x, this.y);
        c.font = "500 8px Plus Jakarta Sans,sans-serif";
        c.fillStyle = rgba(WHITE, 0.45);
        c.fillText(this.sub.toUpperCase(), this.x, this.y + 12);
        c.restore();
      }
    }

    class LineChart {
      x: number;
      y: number;
      w: number;
      h: number;
      color: CorRGB;
      label: string;
      phase: number;
      vy: number;
      pts: Array<{ py: number; spd: number }>;

      constructor(x: number, y: number, w: number, h: number, color: CorRGB, label: string) {
        this.x = x;
        this.y = y;
        this.w = w;
        this.h = h;
        this.color = color;
        this.label = label;
        this.phase = Math.random() * Math.PI * 2;
        this.vy = -(0.04 + Math.random() * 0.04);
        this.pts = Array.from({ length: 10 }, () => ({
          py: 0.15 + Math.random() * 0.7,
          spd: (Math.random() - 0.5) * 0.0005,
        }));
      }

      update() {
        this.y += this.vy + Math.sin(t * 0.004 + this.phase) * 0.18;
        this.pts.forEach((p) => {
          p.py += p.spd;
          if (p.py < 0.06 || p.py > 0.94) p.spd *= -1;
        });
      }

      draw(c: CanvasRenderingContext2D) {
        c.save();
        c.globalAlpha = 0.45;
        const ox = this.x;
        const oy = this.y;

        c.font = "600 9px Plus Jakarta Sans,sans-serif";
        c.fillStyle = rgba(this.color, 0.95);
        c.fillText(this.label, ox, oy - 6);

        const mapped = this.pts.map((p, i) => ({ x: ox + (i / 9) * this.w, y: oy + p.py * this.h }));

        c.beginPath();
        c.moveTo(mapped[0].x, oy + this.h);
        mapped.forEach((p) => c.lineTo(p.x, p.y));
        c.lineTo(mapped[9].x, oy + this.h);
        c.closePath();
        c.fillStyle = rgba(this.color, 0.07);
        c.fill();

        c.setLineDash([5, 5]);
        c.lineWidth = 1.6;
        c.strokeStyle = rgba(this.color, 0.65);
        c.beginPath();
        mapped.forEach((p, i) => (i === 0 ? c.moveTo(p.x, p.y) : c.lineTo(p.x, p.y)));
        c.stroke();
        c.setLineDash([]);

        c.lineWidth = 0.7;
        c.strokeStyle = rgba(this.color, 0.22);
        c.beginPath();
        c.moveTo(ox, oy);
        c.lineTo(ox, oy + this.h);
        c.lineTo(ox + this.w, oy + this.h);
        c.stroke();

        [2, 5, 8].forEach((i) => {
          c.beginPath();
          c.arc(mapped[i].x, mapped[i].y, 2.5, 0, Math.PI * 2);
          c.fillStyle = rgba(this.color, 0.9);
          c.fill();
        });

        c.restore();
      }
    }

    let particles: Particle[] = [];
    let nodes: Node[] = [];
    let floatNums: FloatNum[] = [];
    let lineCharts: LineChart[] = [];

    const resize = () => {
      W = canvas.width = canvas.offsetWidth;
      H = canvas.height = canvas.offsetHeight;
    };

    const initAll = () => {
      resize();
      particles = Array.from({ length: 55 }, () => new Particle());
      nodes = Array.from({ length: 28 }, () => new Node());
      floatNums = LABELS.map((_, i) => new FloatNum(i));
      lineCharts = [
        new LineChart(W * 0.03, H * 0.18, W * 0.17, H * 0.22, TEAL, "CFEM Arrecadação"),
        new LineChart(W * 0.8, H * 0.13, W * 0.17, H * 0.2, GOLD, "Investimento Social"),
        new LineChart(W * 0.03, H * 0.58, W * 0.15, H * 0.2, TEAL, "Emprego Formal"),
        new LineChart(W * 0.82, H * 0.56, W * 0.15, H * 0.18, GOLD, "IDH Municipal"),
      ];
    };

    const drawGrid = () => {
      ctx.strokeStyle = rgba(TEAL, 0.025);
      ctx.lineWidth = 1;
      for (let x = 0; x < W; x += 52) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, H);
        ctx.stroke();
      }
      for (let y = 0; y < H; y += 52) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(W, y);
        ctx.stroke();
      }
    };

    const drawConnections = () => {
      const maxD = 130;
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[i].x - nodes[j].x;
          const dy = nodes[i].y - nodes[j].y;
          const d = Math.sqrt(dx * dx + dy * dy);
          if (d < maxD) {
            ctx.beginPath();
            ctx.moveTo(nodes[i].x, nodes[i].y);
            ctx.lineTo(nodes[j].x, nodes[j].y);
            ctx.strokeStyle = rgba(TEAL, 0.18 * (1 - d / maxD));
            ctx.lineWidth = 1;
            ctx.stroke();
          }
        }
      }
    };

    initAll();

    const desenharQuadro = () => {
      t++;
      ctx.clearRect(0, 0, W, H);
      ctx.fillStyle = "rgba(6,28,24,0.50)";
      ctx.fillRect(0, 0, W, H);
      const g = ctx.createRadialGradient(W * 0.5, H * 0.08, 0, W * 0.5, H * 0.08, H * 0.9);
      g.addColorStop(0, "rgba(0,168,157,0.10)");
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, W, H);

      drawGrid();
      drawConnections();
      particles.forEach((p) => {
        p.update();
        p.draw(ctx);
      });
      nodes.forEach((n) => {
        n.update();
        n.draw(ctx);
      });
      lineCharts.forEach((c) => {
        c.update();
        c.draw(ctx);
      });
      floatNums.forEach((n) => {
        n.update();
        n.draw(ctx);
      });
    };

    const reduzir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const loop = () => {
      desenharQuadro();
      if (!reduzir) rafId = requestAnimationFrame(loop);
    };

    const onResize = () => {
      initAll();
      if (reduzir) desenharQuadro();
    };
    window.addEventListener("resize", onResize);
    loop();

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", onResize);
    };
  }, []);

  return <canvas id="hero-canvas" ref={canvasRef} aria-hidden="true" />;
}
