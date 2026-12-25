"use client";

/**
 * Liquid Chrome Architectural Hero — 60fps WebGL1 GLSL Domain-Warped Molten Mercury + Magnetic CTA
 * Crafted by Momentum Lab · https://momentumlabdev.gumroad.com/l/jewpey?via=21st
 *
 * Adaptación Modas Laura: shader recolorido a bronce/ámbar cálido, marca local,
 * navegación en español y CTA magnético hacia el catálogo.
 */

import React, { useEffect, useRef } from "react";
import { motion, useMotionValue, useSpring } from "framer-motion";
import { ArrowRight } from "lucide-react";

const VERT_SRC = `
attribute vec2 a_pos;
varying vec2 v_uv;
void main() {
  v_uv = a_pos * 0.5 + 0.5;
  gl_Position = vec4(a_pos, 0.0, 1.0);
}
`;

const FRAG_SRC = `
precision highp float;
varying vec2 v_uv;
uniform float u_time;
uniform vec2 u_res;
uniform vec2 u_mouse;

float hash(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(
    mix(hash(i + vec2(0.0, 0.0)), hash(i + vec2(1.0, 0.0)), u.x),
    mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
    u.y
  );
}

float fbm(vec2 p) {
  float v = 0.0;
  float a = 0.52;
  mat2 rot = mat2(0.80, 0.60, -0.60, 0.80);
  for (int i = 0; i < 4; i++) {
    v += a * noise(p);
    p = rot * p * 2.03 + vec2(1.7, 9.2);
    a *= 0.5;
  }
  return v;
}

float heightField(vec2 p, float t, vec2 m) {
  float d = length(p - m);
  vec2 ripple = (p - m) * exp(-d * 1.9) * sin(d * 8.0 - t * 3.2) * 0.24;
  vec2 q = vec2(
    fbm(p * 1.45 + vec2(t * 0.14, -t * 0.09)),
    fbm(p * 1.45 + vec2(5.2 - t * 0.11, 1.3 + t * 0.12))
  );
  vec2 r = vec2(
    fbm(p * 1.6 + 2.4 * q + ripple + vec2(1.7, 9.2) + t * 0.08),
    fbm(p * 1.6 + 2.4 * q - ripple + vec2(8.3, 2.8) - t * 0.07)
  );
  return fbm(p * 1.25 + 2.2 * r);
}

void main() {
  vec2 aspect = vec2(u_res.x / max(u_res.y, 1.0), 1.0);
  vec2 p = (v_uv - 0.5) * aspect * 1.9;
  vec2 m = (u_mouse - 0.5) * aspect * 1.9;

  float h = heightField(p, u_time, m);
  float eps = 0.012;
  float hx = heightField(p + vec2(eps, 0.0), u_time, m);
  float hy = heightField(p + vec2(0.0, eps), u_time, m);

  vec3 n = normalize(vec3((h - hx) * 7.5, (h - hy) * 7.5, 0.38));
  vec3 viewDir = normalize(vec3(0.0, 0.0, 1.0));
  vec3 refl = reflect(-viewDir, n);

  // Reflejos de estudio sobre cromo fundido, en tonos bronce y champán.
  vec3 l1 = normalize(vec3(0.55, 0.72, 0.6));
  vec3 l2 = normalize(vec3(-0.75, -0.35, 0.55));
  float spec1 = pow(max(dot(refl, l1), 0.0), 13.0);
  float spec2 = pow(max(dot(refl, l2), 0.0), 8.0);
  float fresnel = pow(1.0 - max(dot(n, viewDir), 0.0), 2.7);

  float envBand = smoothstep(0.15, 0.85, 0.5 + 0.5 * sin(refl.x * 3.8 + refl.y * 2.6 + h * 4.5));
  // Paleta cobre, miel y oro cálido inspirada en el logo.
  vec3 chromeDark = vec3(0.16, 0.055, 0.020);
  vec3 chromeMid = vec3(0.78, 0.34, 0.10);
  vec3 chromeGold = vec3(1.0, 0.68, 0.24);
  vec3 chromeCream = vec3(1.0, 0.95, 0.82);

  vec3 col = mix(chromeDark, chromeMid, smoothstep(0.18, 0.78, envBand));
  col = mix(col, chromeGold, smoothstep(0.35, 0.92, h) * 0.55);
  col = mix(col, chromeCream, spec1 * 0.9 + fresnel * 0.38);
  col += vec3(1.0, 0.45, 0.12) * spec2 * 0.5;

  // Encuadre central semioscuro para que la tipografía respire y sea legible.
  float centerMask = smoothstep(0.07, 0.78, length((v_uv - vec2(0.5, 0.48)) * vec2(1.08, 1.38)));
  col *= mix(0.44, 1.0, centerMask);

  // Viñeta exterior hacia el cobre profundo de la marca.
  float edgeFade = smoothstep(1.05, 0.25, length((v_uv - 0.5) * vec2(1.14, 1.25)));
  col = mix(vec3(0.36, 0.12, 0.04), col, edgeFade);

  gl_FragColor = vec4(col, 1.0);
}
`;

export interface LiquidChromeHeroProps {
  catalogUrl?: string;
  storeUrl?: string;
  logoUrl?: string;
}

export function LiquidChromeHero({
  catalogUrl = "/catalogo/",
  storeUrl = "/nuestra-tienda/",
  logoUrl = "/static/img/logo_modas_laura-480.webp",
}: LiquidChromeHeroProps): React.ReactElement {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const mouseTarget = useRef({ x: 0.65, y: 0.45 });
  const mouseSmooth = useRef({ x: 0.65, y: 0.45 });

  // Botón principal magnético con física de resorte.
  const btnX = useMotionValue(0);
  const btnY = useMotionValue(0);
  const springX = useSpring(btnX, { stiffness: 260, damping: 18 });
  const springY = useSpring(btnY, { stiffness: 260, damping: 18 });

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const gl = (canvas.getContext("webgl", { antialias: true, powerPreference: "high-performance" }) ||
      canvas.getContext("experimental-webgl")) as WebGLRenderingContext | null;

    let raf = 0;
    let inView = true;
    let pageVisible = !document.hidden;
    let renderFrame: (now: number) => void = () => {};
    let resize = () => {};
    let glCleanup: (() => void) | null = null;

    const tick = (now: number) => {
      renderFrame(now);
      if (!reducedMotion && inView && pageVisible) {
        raf = requestAnimationFrame(tick);
      }
    };

    const schedule = () => {
      cancelAnimationFrame(raf);
      if (!inView || !pageVisible) return;
      if (reducedMotion) {
        renderFrame(performance.now());
      } else {
        raf = requestAnimationFrame(tick);
      }
    };

    const setup2d = () => {
      const ctx2d = canvas.getContext("2d");
      const start = performance.now();
      resize = () => {
        const rect = canvas.getBoundingClientRect();
        const dpr = Math.min(window.devicePixelRatio || 1, 1.35);
        canvas.width = Math.max(1, Math.floor(rect.width * dpr));
        canvas.height = Math.max(1, Math.floor(rect.height * dpr));
      };
      renderFrame = (now: number) => {
        if (!ctx2d) return;
        const t = (now - start) * 0.001;
        const w = canvas.width;
        const h = canvas.height;
        ctx2d.fillStyle = "#5a230f";
        ctx2d.fillRect(0, 0, w, h);
        const g = ctx2d.createRadialGradient(
          w * (0.55 + Math.sin(t * 0.6) * 0.12),
          h * (0.48 + Math.cos(t * 0.5) * 0.08),
          w * 0.04,
          w * 0.5,
          h * 0.5,
          w * 0.58
        );
        g.addColorStop(0, "rgba(255, 207, 128, 0.55)");
        g.addColorStop(0.45, "rgba(214, 108, 36, 0.38)");
        g.addColorStop(1, "rgba(90, 35, 15, 0)");
        ctx2d.fillStyle = g;
        ctx2d.fillRect(0, 0, w, h);
      };
    };

    if (!gl) {
      setup2d();
    } else {
      const compile = (type: number, src: string) => {
        const sh = gl.createShader(type);
        if (!sh) return null;
        gl.shaderSource(sh, src);
        gl.compileShader(sh);
        if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
          gl.deleteShader(sh);
          return null;
        }
        return sh;
      };

      const vs = compile(gl.VERTEX_SHADER, VERT_SRC);
      const fs = compile(gl.FRAGMENT_SHADER, FRAG_SRC);
      const prog = gl.createProgram();
      if (!vs || !fs || !prog) {
        setup2d();
      } else {
        gl.attachShader(prog, vs);
        gl.attachShader(prog, fs);
        gl.linkProgram(prog);

        if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
          gl.deleteShader(vs);
          gl.deleteShader(fs);
          gl.deleteProgram(prog);
          setup2d();
        } else {
          gl.useProgram(prog);
          const buf = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, buf);
          gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);

          const locPos = gl.getAttribLocation(prog, "a_pos");
          gl.enableVertexAttribArray(locPos);
          gl.vertexAttribPointer(locPos, 2, gl.FLOAT, false, 0, 0);

          const uTime = gl.getUniformLocation(prog, "u_time");
          const uRes = gl.getUniformLocation(prog, "u_res");
          const uMouse = gl.getUniformLocation(prog, "u_mouse");

          resize = () => {
            const rect = canvas.getBoundingClientRect();
            const dpr = Math.min(window.devicePixelRatio || 1, 1.35);
            canvas.width = Math.max(1, Math.floor(rect.width * dpr));
            canvas.height = Math.max(1, Math.floor(rect.height * dpr));
            gl.viewport(0, 0, canvas.width, canvas.height);
          };

          const start = performance.now();
          renderFrame = (now: number) => {
            mouseSmooth.current.x += (mouseTarget.current.x - mouseSmooth.current.x) * 0.06;
            mouseSmooth.current.y += (mouseTarget.current.y - mouseSmooth.current.y) * 0.06;

            gl.uniform1f(uTime, (now - start) * 0.001);
            gl.uniform2f(uRes, canvas.width, canvas.height);
            gl.uniform2f(uMouse, mouseSmooth.current.x, mouseSmooth.current.y);
            gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
          };

          glCleanup = () => {
            if (buf) gl.deleteBuffer(buf);
            gl.deleteShader(vs);
            gl.deleteShader(fs);
            gl.deleteProgram(prog);
          };
        }
      }
    }

    resize();
    schedule();

    const handleResize = () => {
      resize();
      if (reducedMotion) schedule();
    };

    const handleVisibility = () => {
      pageVisible = !document.hidden;
      schedule();
    };

    let observer: IntersectionObserver | null = null;
    if ("IntersectionObserver" in window) {
      observer = new IntersectionObserver(
        (entries) => {
          inView = entries[0]?.isIntersecting ?? true;
          schedule();
        },
        { threshold: 0.02 }
      );
      observer.observe(canvas);
    }

    window.addEventListener("resize", handleResize);
    document.addEventListener("visibilitychange", handleVisibility);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", handleResize);
      document.removeEventListener("visibilitychange", handleVisibility);
      observer?.disconnect();
      glCleanup?.();
    };
  }, []);

  return (
    <section
      onPointerMove={(e) => {
        const rect = e.currentTarget.getBoundingClientRect();
        mouseTarget.current = {
          x: (e.clientX - rect.left) / rect.width,
          y: 1 - (e.clientY - rect.top) / rect.height,
        };
      }}
      onPointerLeave={() => {
        mouseTarget.current = { x: 0.65, y: 0.45 };
      }}
      aria-label="Modas Laura, moda para toda la familia en Lago Ranco"
      className="lch-section relative flex w-full flex-col justify-between overflow-hidden border-b border-brand-light/10 bg-[#7a3414] text-brand-cream shadow-[inset_0_1px_0_rgba(255,248,238,0.12)]"
    >
      {/* Superficie líquida WebGL en tonos bronce y champán */}
      <canvas ref={canvasRef} className="pointer-events-none absolute inset-0 h-full w-full" aria-hidden="true" />

      {/* Oscurecimiento inferior suave para integrar el hero con la página */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_50%_118%,rgba(45,24,12,0.58),transparent_58%)]"
      />

      {/* Bloque central */}
      <div className="relative z-10 mx-auto flex w-full max-w-4xl flex-1 flex-col items-center justify-center px-5 pb-10 pt-10 text-center sm:px-6 sm:pb-12 sm:pt-12">
        <motion.div
          initial={{ opacity: 0, scale: 0.88 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
          className="mb-6"
        >
          <span className="flex h-[150px] w-[150px] items-center justify-center rounded-full border-2 border-brand-light/60 bg-[#1c100a]/75 p-2 shadow-[0_0_0_10px_rgba(243,196,124,0.08),0_26px_58px_rgba(0,0,0,0.52)] backdrop-blur-md sm:h-[176px] sm:w-[176px]">
            <img
              src={logoUrl}
              alt=""
              width="176"
              height="176"
              className="h-full w-full rounded-full object-cover"
              decoding="async"
            />
          </span>
        </motion.div>

        <motion.p
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, delay: 0.08 }}
          className="mb-4 inline-flex items-center gap-2 text-[9px] font-bold uppercase tracking-[0.24em] text-brand-light sm:text-[10px]"
        >
          <span className="h-1.5 w-1.5 rounded-full bg-brand-light shadow-[0_0_14px_rgba(243,196,124,0.9)]" aria-hidden="true" />
          Modas Laura · Lago Ranco
        </motion.p>

        <motion.h1
          initial={{ opacity: 0, y: 18, filter: "blur(8px)" }}
          animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
          transition={{ duration: 0.75, ease: [0.16, 1, 0.3, 1] }}
          className="font-serif text-balance text-[clamp(2.85rem,7vw,5.35rem)] font-medium leading-[0.98] tracking-[-0.045em] text-white drop-shadow-[0_14px_38px_rgba(0,0,0,0.82)]"
        >
          ¡Tu próximo look
          <br />
          <span className="italic text-brand-light">te espera aquí!</span>
        </motion.h1>

        <motion.p
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.65, delay: 0.14 }}
          className="mt-5 max-w-[520px] text-sm leading-relaxed text-white/80 sm:text-[15px]"
        >
          Moda para mujer, hombre y niños, con opciones para cada día y atención cercana en Lago Ranco.
        </motion.p>

        {/* CTA magnética + botón esmerilado de tienda */}
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.65, delay: 0.24 }}
          className="mt-8 flex flex-wrap items-center justify-center gap-3.5"
        >
          <motion.a
            href={catalogUrl}
            style={{ x: springX, y: springY }}
            onPointerMove={(e) => {
              if (e.pointerType === "touch") return;
              const r = e.currentTarget.getBoundingClientRect();
              btnX.set((e.clientX - (r.left + r.width / 2)) * 0.22);
              btnY.set((e.clientY - (r.top + r.height / 2)) * 0.22);
            }}
            onPointerLeave={() => {
              btnX.set(0);
              btnY.set(0);
            }}
            whileTap={{ scale: 0.96 }}
            className="inline-flex min-h-[48px] items-center gap-2 rounded-full bg-[linear-gradient(120deg,#ffe0a9_0%,#e8ad60_48%,#cf8b37_100%)] px-6 py-3 text-[13px] font-extrabold text-brand-ink shadow-[0_16px_40px_rgba(226,155,72,0.34),inset_0_1px_0_rgba(255,255,255,0.45)] transition-[filter] hover:brightness-105"
          >
            <span>Ver catálogo</span>
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </motion.a>

          <a
            href={storeUrl}
            className="inline-flex min-h-[48px] items-center gap-2.5 rounded-full border border-white/20 bg-black/50 px-5 py-3 text-xs font-semibold text-brand-cream/95 backdrop-blur-xl transition-colors hover:border-brand-light/45 hover:text-white"
          >
            <span>Nuestra tienda</span>
          </a>
        </motion.div>
      </div>

      {/* Lectura inferior discreta con los sellos de la tienda */}
      <div className="lch-bar relative z-10 flex flex-wrap items-center justify-center gap-x-2 gap-y-1 pb-5 text-center font-mono text-[9px] uppercase tracking-[0.2em] text-white/70 sm:text-[10px]">
        <span>Moda para toda la familia</span>
        <span aria-hidden="true">·</span>
        <span>Retiro en tienda</span>
        <span aria-hidden="true" className="hidden sm:inline">·</span>
        <span className="hidden sm:inline">Atención personalizada</span>
      </div>
    </section>
  );
}

export default LiquidChromeHero;
