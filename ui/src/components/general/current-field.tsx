import { useReducedMotion } from "motion/react"
import { useEffect, useRef } from "react"

const FRAME_MS = 1000 / 24

const VERTEX = `
attribute vec2 corner;
void main() { gl_Position = vec4(corner, 0.0, 1.0); }
`

const FRAGMENT = `
precision mediump float;
uniform vec2 size;
uniform float time;
uniform float energy;
uniform vec3 ink;

float wave(vec2 p, float t) {
  float bend = sin(p.x * 1.3 + t) * 0.5 + sin(p.x * 2.9 - t * 0.7) * 0.22;
  float swell = sin(p.y * 2.1 + p.x * 0.8 - t * 0.5) * 0.35;
  return p.y * 1.6 + bend + swell;
}

void main() {
  vec2 p = gl_FragCoord.xy / size.y;
  float level = wave(p, time * (0.25 + energy)) * 4.0;
  float line = abs(fract(level) - 0.5);
  float width = 4.0 * 1.6 / size.y * 2.2;
  float stroke = 1.0 - smoothstep(width * 0.4, width * 1.6, line);
  float side = smoothstep(0.3, 1.0, gl_FragCoord.x / size.x);
  float fade = side * smoothstep(0.0, 0.35, gl_FragCoord.y / size.y);
  float alpha = stroke * fade * (0.3 + 0.35 * energy);
  gl_FragColor = vec4(ink * alpha, alpha);
}
`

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

function CurrentField({ active }: { active: boolean }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const goal = useRef(0)
  const still = useReducedMotion()

  useEffect(() => {
    goal.current = active ? 1 : 0
  }, [active])

  useEffect(() => {
    const element = canvas.current
    const gl = element?.getContext("webgl", { premultipliedAlpha: true })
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
    const [size, time, energy, ink] = ["size", "time", "energy", "ink"].map(at)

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
      const brand = getComputedStyle(element).color.match(/[\d.]+/g) ?? []
      const [red = 0, green = 0, blue = 0] = brand.map(Number)
      gl.viewport(0, 0, element.width, element.height)
      gl.uniform2f(size, element.width, element.height)
      gl.uniform1f(time, clock)
      gl.uniform1f(energy, power)
      gl.uniform3f(ink, red / 255, green / 255, blue / 255)
      gl.drawArrays(gl.TRIANGLES, 0, 3)
    }
    const tick = (now: number) => {
      frame = requestAnimationFrame(tick)
      if (now - last < FRAME_MS) return
      const step = Math.min((now - last) / 1000, 0.1)
      last = now
      power += (goal.current - power) * Math.min(1, step * 2)
      clock += step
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
      data-slot="current-field"
      ref={canvas}
      aria-hidden
      className="pointer-events-none absolute inset-0 size-full text-brand"
    />
  )
}

export { CurrentField }
