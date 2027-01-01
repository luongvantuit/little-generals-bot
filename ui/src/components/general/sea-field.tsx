import { useReducedMotion } from "motion/react"
import { useEffect, useRef } from "react"

const FRAME_MS = 1000 / 24

const VERTEX = `
attribute vec2 corner;
void main() { gl_Position = vec4(corner, 0.0, 1.0); }
`

const FRAGMENT = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform vec2 size;
uniform float time;
uniform float energy;
uniform vec3 deep;
uniform vec3 glow;

vec2 scatter(vec2 cell) {
  vec2 mixed = vec2(dot(cell, vec2(127.1, 311.7)), dot(cell, vec2(269.5, 183.3)));
  return fract(sin(mixed) * 4375.85);
}

float net(vec2 p, float t) {
  vec2 cell = floor(p);
  vec2 inside = fract(p);
  float near = 8.0;
  float second = 8.0;
  for (int y = -1; y <= 1; y++) {
    for (int x = -1; x <= 1; x++) {
      vec2 step = vec2(float(x), float(y));
      vec2 drift = 0.5 + 0.42 * sin(t + 6.283 * scatter(cell + step));
      float away = length(step + drift - inside);
      second = min(second, max(near, away));
      near = min(near, away);
    }
  }
  return pow(1.0 - smoothstep(0.0, 0.42, second - near), 3.0);
}

void main() {
  vec2 uv = gl_FragCoord.xy / size;
  vec2 p = gl_FragCoord.xy / size.y;
  p += 0.06 * sin(p.yx * 5.0 + time * 0.6);
  p.y *= 1.5 - 0.4 * uv.y;
  float light = net(p * 2.6, time) * 0.7 + net(p * 4.3 + 7.0, time * 1.3) * 0.3;
  float slant = p.x * 2.2 - uv.y * 1.6;
  float rays = 0.5 + 0.5 * sin(slant * 2.1 + time * 0.3) * sin(slant * 3.7 - time * 0.2);
  float side = smoothstep(0.25, 0.9, uv.x);
  float height = smoothstep(-0.2, 1.1, uv.y);
  vec3 water = mix(deep, glow, side * height * (0.05 + 0.07 * rays));
  water = mix(water, glow, light * side * height * (0.2 + 0.3 * energy));
  gl_FragColor = vec4(water, 1.0);
}
`

const channels = (colour: string) =>
  (colour.match(/[\d.]+/g) ?? []).slice(0, 3).map((part) => Number(part) / 255)

function build(gl: WebGLRenderingContext) {
  const program = gl.createProgram()
  for (const [kind, source] of [
    [gl.VERTEX_SHADER, VERTEX],
    [gl.FRAGMENT_SHADER, FRAGMENT],
  ] as const) {
    const shader = gl.createShader(kind)
    if (!shader) return null
    gl.shaderSource(shader, source)
    gl.compileShader(shader)
    gl.attachShader(program, shader)
  }
  gl.linkProgram(program)
  return gl.getProgramParameter(program, gl.LINK_STATUS) ? program : null
}

function SeaField({ active }: { active: boolean }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const goal = useRef(0)
  const still = useReducedMotion()

  useEffect(() => {
    goal.current = active ? 1 : 0
  }, [active])

  useEffect(() => {
    const element = canvas.current
    const gl = element?.getContext("webgl", { alpha: false })
    const program = gl && build(gl)
    if (!element || !gl || !program) return
    gl.useProgram(program)
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(
      gl.ARRAY_BUFFER,
      new Float32Array([-1, -1, 3, -1, -1, 3]),
      gl.STATIC_DRAW
    )
    const corner = gl.getAttribLocation(program, "corner")
    gl.enableVertexAttribArray(corner)
    gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0)
    const at = (name: string) => gl.getUniformLocation(program, name)
    const [size, time, energy, deep, glow] = [
      "size",
      "time",
      "energy",
      "deep",
      "glow",
    ].map(at)

    let frame = 0
    let last = 0
    let clock = 20
    let power = goal.current
    const draw = () => {
      const width = element.clientWidth
      const height = element.clientHeight
      const scale = Math.min(window.devicePixelRatio, 2)
      if (
        element.width !== width * scale ||
        element.height !== height * scale
      ) {
        element.width = width * scale
        element.height = height * scale
      }
      const style = getComputedStyle(element)
      gl.uniform3fv(deep, channels(style.backgroundColor))
      gl.uniform3fv(glow, channels(style.color))
      gl.viewport(0, 0, element.width, element.height)
      gl.uniform2f(size, element.width, element.height)
      gl.uniform1f(time, clock)
      gl.uniform1f(energy, power)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    }
    const tick = (now: number) => {
      frame = requestAnimationFrame(tick)
      if (now - last < FRAME_MS) return
      const step = Math.min((now - last) / 1000, 0.1)
      last = now
      power += (goal.current - power) * Math.min(1, step * 2)
      clock += step * (0.45 + 0.9 * power)
      draw()
    }
    const observer = new ResizeObserver(draw)
    observer.observe(element)
    if (still) draw()
    else frame = requestAnimationFrame(tick)
    return () => {
      cancelAnimationFrame(frame)
      observer.disconnect()
    }
  }, [still])

  return (
    <canvas
      data-slot="sea-field"
      ref={canvas}
      aria-hidden
      className="pointer-events-none absolute inset-0 size-full bg-background text-brand"
    />
  )
}

export { SeaField }
