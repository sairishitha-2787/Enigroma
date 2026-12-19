import React, { useEffect, useRef } from 'react'
import { useReducedMotion } from 'framer-motion'

interface NebulaBackdropProps {
  variant: 'landing' | 'dashboard'
  /** Landing intro stage drives the real-time procedural nebula expansion */
  nebulaStage?: 'nebula' | 'tagline' | 'arriving' | 'revealed'
}

interface GasCloud {
  angle: number
  dist: number
  speed: number
  curl: number
  radius: number
  baseAlpha: number
  colorIdx: number
  driftPhase: number
  driftSpeed: number
  stretch: number
  rotation: number
  onJet: boolean
}

// Anchored seamlessly to Not Tonight (#0D0819), Darkest Red (#270205), deep oxblood,
// plum (#4B135B), and chocolate melange (#340B01) — pure velvety clouds, zero stars
const PALETTE_SPRITES: Array<[number, number, number]> = [
  [58, 12, 68],    // 0: Deep muted plum (#4B135B darkened)
  [82, 24, 88],    // 1: Muted violet
  [68, 5, 11],     // 2: Deep oxblood red (derived from #270205)
  [39, 2, 5],      // 3: Exact Darkest Red #270205
  [52, 11, 1],     // 4: Exact Chocolate Melange #340B01
  [96, 16, 20],    // 5: Warm dark crimson inner filament
]

function createCloudSprite(rgb: [number, number, number]): HTMLCanvasElement {
  const size = 256
  const off = document.createElement('canvas')
  off.width = size
  off.height = size
  const c = off.getContext('2d')!
  const g = c.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2)
  g.addColorStop(0.0, `rgba(${rgb[0]}, ${rgb[1]}, ${rgb[2]}, 0.5)`)
  g.addColorStop(0.28, `rgba(${rgb[0]}, ${rgb[1]}, ${rgb[2]}, 0.28)`)
  g.addColorStop(0.62, `rgba(${rgb[0]}, ${rgb[1]}, ${rgb[2]}, 0.08)`)
  g.addColorStop(1.0, `rgba(${rgb[0]}, ${rgb[1]}, ${rgb[2]}, 0.0)`)
  c.fillStyle = g
  c.fillRect(0, 0, size, size)
  return off
}

/**
 * Pure velvety volumetric nebula backdrop (no stars or cross-flares).
 * Opens with two whisper-soft expanding harmonic waves riding behind billowing
 * dark crimson/plum/chocolate gas clouds, settling seamlessly into Not Tonight (#0D0819).
 */
export const NebulaBackdrop: React.FC<NebulaBackdropProps> = ({
  variant,
  nebulaStage = 'revealed',
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const reduceMotion = useReducedMotion()
  const stageRef = useRef(nebulaStage)
  const bloomStartRef = useRef<number | null>(null)

  useEffect(() => {
    const prev = stageRef.current
    stageRef.current = nebulaStage
    if (nebulaStage === 'nebula' && prev !== 'nebula') {
      bloomStartRef.current = performance.now()
    }
  }, [nebulaStage])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let width = window.innerWidth
    let height = window.innerHeight
    const dpr = Math.min(window.devicePixelRatio || 1, 2)
    const isLanding = variant === 'landing'

    const resize = () => {
      width = window.innerWidth
      height = window.innerHeight
      canvas.width = Math.floor(width * dpr)
      canvas.height = Math.floor(height * dpr)
      canvas.style.width = `${width}px`
      canvas.style.height = `${height}px`
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    }
    resize()

    let seed = isLanding ? 1896 : 1907
    const rand = () => {
      seed = (seed * 1664525 + 1013904223) % 4294967296
      return seed / 4294967296
    }

    const sprites = PALETTE_SPRITES.map(createCloudSprite)
    const jetAngle = 0.59

    const maxSpan = Math.max(width, height)
    const cloudCount = isLanding ? 64 : 30
    const clouds: GasCloud[] = Array.from({ length: cloudCount }, (_, i) => {
      const onJet = i < (isLanding ? 22 : 10)
      if (onJet) {
        const side = i % 2 === 0 ? 1 : -1
        const spread = (rand() - 0.5) * 0.26
        const angle = jetAngle + (side === -1 ? Math.PI : 0) + spread
        const dist = (0.04 + Math.pow(rand(), 0.78) * 0.68) * maxSpan * 0.56
        return {
          angle,
          dist,
          speed: 0.6 + rand() * 0.65,
          curl: (rand() - 0.5) * 0.28,
          radius: 108 + rand() * 145,
          baseAlpha: 0.14 + rand() * 0.14,
          colorIdx: i % 3 === 0 ? 5 : 2,
          driftPhase: rand() * Math.PI * 2,
          driftSpeed: 0.00018 + rand() * 0.00024,
          stretch: 1.65 + rand() * 0.85,
          rotation: angle,
          onJet: true,
        }
      }

      const angle = rand() * Math.PI * 2
      const ring = 0.08 + Math.pow(rand(), 0.7) * 0.64
      const colorPick = rand()
      const colorIdx =
        colorPick > 0.76 ? 3 : colorPick > 0.54 ? 2 : colorPick > 0.34 ? 1 : colorPick > 0.16 ? 0 : 4
      return {
        angle,
        dist: ring * maxSpan * 0.58,
        speed: 0.4 + rand() * 0.65,
        curl: (rand() - 0.5) * 0.58,
        radius: 150 + rand() * 230,
        baseAlpha: 0.13 + rand() * 0.14,
        colorIdx,
        driftPhase: rand() * Math.PI * 2,
        driftSpeed: 0.00014 + rand() * 0.00022,
        stretch: 1.1 + rand() * 0.58,
        rotation: rand() * Math.PI,
        onJet: false,
      }
    })

    if (bloomStartRef.current === null) {
      bloomStartRef.current = performance.now()
    }

    let rafId = 0
    let smoothIntensity = isLanding ? (stageRef.current === 'nebula' ? 0.94 : 0.54) : 0.21

    const render = (now: number) => {
      const stage = stageRef.current
      const elapsed = reduceMotion ? 6 : Math.max(0, (now - (bloomStartRef.current ?? now)) / 1000)

      // Smooth decelerating radial expansion from tight seed outward
      const expansion = reduceMotion || !isLanding ? 0.92 : 1 - Math.exp(-elapsed * 1.12)

      const targetIntensity = !isLanding
        ? 0.21
        : stage === 'nebula'
        ? 0.94
        : stage === 'tagline'
        ? 0.7
        : stage === 'arriving'
        ? 0.58
        : 0.52
      smoothIntensity += (targetIntensity - smoothIntensity) * 0.024

      // Not Tonight (#0D0819) midnight canvas
      ctx.globalCompositeOperation = 'source-over'
      ctx.fillStyle = '#0D0819'
      ctx.fillRect(0, 0, width, height)

      const baseGrad = ctx.createRadialGradient(
        width * (isLanding ? 0.54 : 0.66),
        height * (isLanding ? 0.46 : 0.36),
        0,
        width * 0.5,
        height * 0.5,
        Math.max(width, height) * 0.78
      )
      baseGrad.addColorStop(0, isLanding ? '#190B22' : '#11091D')
      baseGrad.addColorStop(0.56, '#0D0819')
      baseGrad.addColorStop(1, '#080411')
      ctx.fillStyle = baseGrad
      ctx.fillRect(0, 0, width, height)

      const cx = isLanding ? width * (0.5 + 0.06 * expansion) : width * 0.62
      const cy = isLanding ? height * (0.5 - 0.04 * expansion) : height * 0.42

      ctx.globalCompositeOperation = 'screen'

      // Subtle expanding concentric harmonic waves during the opening nebula bloom
      if (isLanding && !reduceMotion && elapsed < 3.4) {
        const ringProgress = elapsed / 3.4
        const easeOut = 1 - Math.pow(1 - ringProgress, 2.4)
        const ringFade =
          Math.sin(Math.min(1, ringProgress * 1.15) * Math.PI) * (1 - ringProgress * 0.75)

        const r1 = 36 + easeOut * maxSpan * 0.56
        const rg1 = ctx.createRadialGradient(cx, cy, Math.max(0, r1 - 92), cx, cy, r1 + 68)
        rg1.addColorStop(0.0, 'rgba(13, 8, 25, 0)')
        rg1.addColorStop(0.46, `rgba(112, 43, 124, ${(ringFade * 0.045).toFixed(3)})`)
        rg1.addColorStop(0.68, `rgba(136, 90, 98, ${(ringFade * 0.035).toFixed(3)})`)
        rg1.addColorStop(0.86, `rgba(52, 11, 1, ${(ringFade * 0.03).toFixed(3)})`)
        rg1.addColorStop(1.0, 'rgba(13, 8, 25, 0)')
        ctx.fillStyle = rg1
        ctx.beginPath()
        ctx.arc(cx, cy, r1 + 68, 0, Math.PI * 2)
        ctx.fill()

        if (elapsed > 0.24) {
          const p2 = Math.min(1, (elapsed - 0.24) / 3.0)
          const e2 = 1 - Math.pow(1 - p2, 2.2)
          const f2 = Math.sin(p2 * Math.PI) * 0.65
          const r2 = 20 + e2 * maxSpan * 0.38
          const rg2 = ctx.createRadialGradient(cx, cy, Math.max(0, r2 - 58), cx, cy, r2 + 52)
          rg2.addColorStop(0.0, 'rgba(13, 8, 25, 0)')
          rg2.addColorStop(0.5, `rgba(196, 174, 182, ${(f2 * 0.028).toFixed(3)})`)
          rg2.addColorStop(0.82, `rgba(88, 16, 28, ${(f2 * 0.024).toFixed(3)})`)
          rg2.addColorStop(1.0, 'rgba(13, 8, 25, 0)')
          ctx.fillStyle = rg2
          ctx.beginPath()
          ctx.arc(cx, cy, r2 + 52, 0, Math.PI * 2)
          ctx.fill()
        }
      }

      // Soft central core exhale (never glaring)
      const corePulse = reduceMotion ? 1 : 0.9 + 0.1 * Math.sin(now * 0.00075)
      const corePeak = !isLanding
        ? 0.11
        : stage === 'nebula'
        ? 0.5 * Math.sin(Math.min(1, elapsed / 2.6) * Math.PI * 0.5 + 0.18)
        : 0.3 * smoothIntensity * 1.38
      const coreR = (isLanding ? 92 + expansion * 270 : 280) * corePulse
      const cg = ctx.createRadialGradient(cx, cy, 0, cx, cy, coreR)
      cg.addColorStop(0.0, `rgba(198, 168, 164, ${(corePeak * 0.24).toFixed(3)})`)
      cg.addColorStop(0.16, `rgba(116, 20, 26, ${(corePeak * 0.5).toFixed(3)})`)
      cg.addColorStop(0.4, `rgba(74, 8, 14, ${(corePeak * 0.44).toFixed(3)})`)
      cg.addColorStop(0.68, `rgba(39, 2, 5, ${(corePeak * 0.34).toFixed(3)})`)
      cg.addColorStop(0.86, `rgba(52, 11, 1, ${(corePeak * 0.18).toFixed(3)})`)
      cg.addColorStop(1.0, 'rgba(13, 8, 25, 0)')
      ctx.fillStyle = cg
      ctx.fillRect(cx - coreR, cy - coreR, coreR * 2, coreR * 2)

      // Softly feathered diagonal bipolar plume
      ctx.save()
      ctx.translate(cx, cy)
      ctx.rotate(jetAngle + (reduceMotion ? 0 : Math.sin(now * 0.0002) * 0.02))
      const beamLen = maxSpan * (isLanding ? 0.24 + 0.52 * expansion : 0.54)
      const beamWid = isLanding ? 88 + 68 * expansion : 122
      const beamAlpha = smoothIntensity * (isLanding ? 0.32 : 0.09) * corePulse
      ctx.scale(1, beamWid / beamLen)
      const bg = ctx.createRadialGradient(0, 0, 0, 0, 0, beamLen)
      bg.addColorStop(0.0, `rgba(112, 18, 24, ${(beamAlpha * 0.84).toFixed(3)})`)
      bg.addColorStop(0.28, `rgba(68, 6, 12, ${(beamAlpha * 0.56).toFixed(3)})`)
      bg.addColorStop(0.62, `rgba(39, 2, 5, ${(beamAlpha * 0.28).toFixed(3)})`)
      bg.addColorStop(1.0, 'rgba(13, 8, 25, 0)')
      ctx.fillStyle = bg
      ctx.beginPath()
      ctx.arc(0, 0, beamLen, 0, Math.PI * 2)
      ctx.fill()
      ctx.restore()

      // Smooth billowing volumetric gas clouds
      for (const c of clouds) {
        const swirl = reduceMotion
          ? 0
          : c.curl * expansion * (c.onJet ? 0.16 : 0.72) +
            Math.sin(now * c.driftSpeed + c.driftPhase) * (c.onJet ? 0.03 : 0.07)
        const a = c.angle + swirl
        const d =
          c.dist *
          (isLanding ? 0.06 + 0.94 * Math.pow(expansion, 0.82) : 1) *
          (0.94 + 0.06 * c.speed)
        const px = cx + Math.cos(a) * d
        const py = cy + Math.sin(a) * d * (c.onJet ? 0.92 : 0.8)

        const breath = reduceMotion
          ? 1
          : 0.93 + 0.07 * Math.sin(now * c.driftSpeed * 2.1 + c.driftPhase)
        const drawR = c.radius * (isLanding ? 0.44 + 0.64 * expansion : 0.96) * breath
        const introFade = isLanding ? 0.22 + 0.78 * Math.min(1, elapsed * 0.92) : 1
        const alpha = c.baseAlpha * smoothIntensity * introFade

        ctx.save()
        ctx.globalAlpha = Math.max(0, Math.min(0.42, alpha))
        ctx.translate(px, py)
        ctx.rotate(c.rotation + swirl * 0.4)
        ctx.scale(c.stretch, 1)
        ctx.drawImage(sprites[c.colorIdx], -drawR, -drawR, drawR * 2, drawR * 2)
        ctx.restore()
      }

      ctx.globalCompositeOperation = 'source-over'

      if (!reduceMotion) {
        rafId = requestAnimationFrame(render)
      }
    }

    render(performance.now())
    window.addEventListener('resize', resize)
    return () => {
      window.removeEventListener('resize', resize)
      if (rafId) cancelAnimationFrame(rafId)
    }
  }, [variant, reduceMotion])

  return (
    <div
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#0D0819]"
      aria-hidden="true"
    >
      <canvas ref={canvasRef} className="absolute inset-0 h-full w-full" />
      <div
        className="absolute inset-0"
        style={{
          background:
            'radial-gradient(circle at 52% 46%, transparent 46%, rgba(6, 3, 14, 0.58) 100%)',
        }}
      />
    </div>
  )
}
