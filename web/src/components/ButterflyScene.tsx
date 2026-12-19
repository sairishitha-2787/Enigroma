import React, { useEffect, useRef } from 'react'
import { useReducedMotion, useScroll, useTransform, motion } from 'framer-motion'

export type IntroPhase = 'nebula' | 'tagline' | 'arriving' | 'revealed'

interface ButterflySceneProps {
  phase: IntroPhase
}

/**
 * Biomechanically-inspired butterfly kinematic waveform (0..1 cycle -> stroke angle in degrees).
 * Grounded in real lepidopteran flight studies:
 *  - Asymmetric stroke: brisk power DOWNSTROKE (lift + Leading-Edge Vortex) vs softer UPSTROKE.
 *  - Brief dorsal "clap-and-fling" hover hesitation at the top of the upstroke.
 * Returns { wingDeg, liftImpulse, pitchImpulse } so vertical bobbing and body pitch stay
 * naturally phase-locked with every wingbeat (with realistic aerodynamic phase lag).
 */
function sampleButterflyCycle(cycle: number, amplitude: number) {
  const u = ((cycle % 1) + 1) % 1 // normalize to [0, 1)

  // Piecewise smooth kinematic profile:
  // 0.00 - 0.36: Power downstroke (wings open rapidly from closed dorsal position)
  // 0.36 - 0.48: Ventral transition cushion
  // 0.48 - 0.86: Active softer upstroke (sweeping up for horizontal thrust)
  // 0.86 - 1.00: Brief dorsal clap-and-fling pause near top
  let stroke = 0
  if (u < 0.36) {
    const t = u / 0.36
    // Brisk S-curve downstroke
    stroke = 1 - Math.cos(t * Math.PI) * 0.5 - 0.5
    stroke = Math.pow(stroke, 0.82)
  } else if (u < 0.48) {
    const t = (u - 0.36) / 0.12
    stroke = 1 - 0.08 * (1 - Math.cos(t * Math.PI * 0.5))
  } else if (u < 0.86) {
    const t = (u - 0.48) / 0.38
    // Softer, slightly slower upstroke return
    const ease = 0.5 - 0.5 * Math.cos(t * Math.PI)
    stroke = 0.92 * (1 - ease)
  } else {
    // Brief clap-and-fling micro-hesitation at peak elevation
    const t = (u - 0.86) / 0.14
    stroke = 0.04 * Math.sin(t * Math.PI)
  }

  // Angle maps stroke 0 (raised together near dorsal plane) -> 1 (swept wide open)
  const closedDeg = amplitude * 1.08
  const openDeg = amplitude * 0.14
  const wingDeg = closedDeg - stroke * (closedDeg - openDeg)

  // Phase-lagged vertical heave: body rises slightly after downstroke peaks, settles on upstroke
  const lagU = ((u - 0.12) + 1) % 1
  const liftImpulse = Math.sin(lagU * Math.PI * 2 - 0.3)

  // Coupled body pitch: pitches nose slightly up during lift spike, level/forward during thrust
  const pitchU = ((u - 0.05) + 1) % 1
  const pitchImpulse = Math.sin(pitchU * Math.PI * 2)

  return { wingDeg, liftImpulse, pitchImpulse }
}

/**
 * Cubic Bezier helper for silky organic arrival trajectory.
 */
function cubicBezier(p0: number, p1: number, p2: number, p3: number, t: number) {
  const m = 1 - t
  return m * m * m * p0 + 3 * m * m * t * p1 + 3 * m * t * t * p2 + t * t * t * p3
}

/**
 * LANDING PAGE ONLY — Uses the user's EXACT transparent butterfly PNG (`/assets/butterfly.png`)
 * driven by a real-time biomechanics `requestAnimationFrame` kinematic engine.
 * Hidden during 'nebula' & 'tagline' phases, then glides gracefully in and stays alive with
 * natural bobbing, asymmetric wingbeats, coupled body pitch, and scroll parallax.
 */
export const ButterflyScene: React.FC<ButterflySceneProps> = ({ phase }) => {
  const reduceMotion = useReducedMotion()
  const { scrollYProgress } = useScroll()

  const scrollY = useTransform(scrollYProgress, [0, 0.5, 1], ['0vh', '10vh', '16vh'])
  const scrollX = useTransform(scrollYProgress, [0, 0.5, 1], ['0vw', '-2vw', '1.8vw'])
  // Starts at 1.0 so transitioning from 'arriving' -> 'revealed' never flashes opacity downward
  const scrollOpacity = useTransform(scrollYProgress, [0, 0.25, 0.85, 1], [1, 0.78, 0.58, 0.48])

  const bodyRef = useRef<HTMLDivElement | null>(null)
  const planeRef = useRef<HTMLDivElement | null>(null)
  const leftWingRef = useRef<HTMLImageElement | null>(null)
  const rightWingRef = useRef<HTMLImageElement | null>(null)

  // Keep live phase inside ref so rAF transitions seamlessly with ZERO jump or snap!
  const phaseRef = useRef<IntroPhase>(phase)
  const arrivalStartRef = useRef<number | null>(null)

  useEffect(() => {
    phaseRef.current = phase
    if (phase === 'arriving') {
      arrivalStartRef.current = performance.now()
    }
  }, [phase])

  useEffect(() => {
    if (reduceMotion) return

    let cycle = 0.0
    let lastTime = performance.now()
    let rafId = 0

    // Smoothed blend states for seamless transition between hidden -> arriving -> revealed
    let currentAmp = 48
    let currentFreq = 1.6 // beats per second during flight (~1.5-2Hz stylized for quiet luxury)
    let currentOpacity = 0
    let currentScale = 0.45
    let currentXvw = -44
    let currentYvh = 26
    let currentBank = -22

    const tick = (now: number) => {
      const dt = Math.min(0.05, (now - lastTime) / 1000)
      lastTime = now
      const p = phaseRef.current

      let targetXvw = 0
      let targetYvh = 0
      let targetScale = 1
      let targetBank = -8
      let targetOpacity = 0
      let targetAmp = 34
      let targetFreq = 0.42
      let bobGain = 10

      if (p === 'nebula' || p === 'tagline') {
        targetXvw = -44
        targetYvh = 26
        targetScale = 0.42
        targetBank = -24
        targetOpacity = 0
        targetAmp = 54
        targetFreq = 1.5
        bobGain = 0
      } else if (p === 'arriving') {
        const start = arrivalStartRef.current ?? now
        const elapsed = (now - start) / 1000
        const duration = 2.75
        const rawT = Math.max(0, Math.min(1, elapsed / duration))
        // Smooth ease-out-quart/quint deceleration onto resting perch
        const t = 1 - Math.pow(1 - rawT, 3.2)

        // Sweeping organic S-arc from distant lower-left up & across into upper-right hero
        targetXvw = cubicBezier(-44, -24, -6, 0, t)
        targetYvh = cubicBezier(26, -6, -9, 0, t)
        targetScale = cubicBezier(0.42, 0.72, 0.98, 1.0, t)

        // Bank angle naturally follows horizontal arc tangent then levels softly
        targetBank = cubicBezier(-26, -12, -2, -8, t)
        targetOpacity = Math.min(0.9, rawT * 2.6)

        // Smoothly slow down wingbeat frequency & amplitude as butterfly lands
        targetFreq = 1.55 - 1.05 * Math.pow(t, 1.4)
        targetAmp = 58 - 22 * t
        bobGain = 14 - 4 * t
      } else {
        // Revealed: gentle buoyant figure-eight hover drift + calm resting double-tempo beats
        const slow = now * 0.00055
        targetXvw = Math.sin(slow) * 1.1
        targetYvh = Math.sin(slow * 2) * 1.4
        targetScale = 1
        targetBank = -8 + Math.cos(slow) * 3.5
        targetOpacity = 0.82
        targetFreq = 0.36
        targetAmp = 34
        bobGain = 9
      }

      // Exponential smoothing prevents ANY sudden snapping between states
      const smooth = p === 'arriving' ? 1 - Math.exp(-dt * 9.5) : 1 - Math.exp(-dt * 3.4)
      currentXvw += (targetXvw - currentXvw) * smooth
      currentYvh += (targetYvh - currentYvh) * smooth
      currentScale += (targetScale - currentScale) * smooth
      currentBank += (targetBank - currentBank) * smooth
      currentOpacity += (targetOpacity - currentOpacity) * (1 - Math.exp(-dt * 4.2))
      currentAmp += (targetAmp - currentAmp) * (1 - Math.exp(-dt * 2.8))
      currentFreq += (targetFreq - currentFreq) * (1 - Math.exp(-dt * 2.6))

      // Advance kinematic wingbeat phase continuously
      cycle += dt * currentFreq
      const { wingDeg, liftImpulse, pitchImpulse } = sampleButterflyCycle(cycle, currentAmp)

      // Biomechanical body heave (px) & coupled pitch (deg)
      const heaveY = liftImpulse * bobGain
      const bodyPitchX = 16 + pitchImpulse * (p === 'arriving' ? 7 : 3.2)
      const bodyYawY = -18 + Math.cos(cycle * Math.PI * 2) * 2.4
      const wingSweepZ = Math.max(0, (wingDeg - 12) * 0.065)

      if (bodyRef.current) {
        bodyRef.current.style.opacity = currentOpacity.toFixed(3)
        bodyRef.current.style.transform = `translate3d(${currentXvw.toFixed(2)}vw, calc(${currentYvh.toFixed(2)}vh + ${heaveY.toFixed(1)}px), 0) rotate(${currentBank.toFixed(2)}deg) scale(${currentScale.toFixed(3)})`
      }

      if (planeRef.current) {
        planeRef.current.style.transform = `rotateX(${bodyPitchX.toFixed(2)}deg) rotateY(${bodyYawY.toFixed(2)}deg)`
      }

      if (leftWingRef.current && rightWingRef.current) {
        leftWingRef.current.style.transform = `rotateY(${wingDeg.toFixed(2)}deg) rotateZ(${wingSweepZ.toFixed(2)}deg)`
        rightWingRef.current.style.transform = `rotateY(${(-wingDeg).toFixed(2)}deg) rotateZ(${(-wingSweepZ).toFixed(2)}deg)`
      }

      rafId = requestAnimationFrame(tick)
    }

    rafId = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(rafId)
  }, [reduceMotion])

  const isRevealed = phase === 'revealed'

  return (
    <div
      className="pointer-events-none fixed inset-0 z-[2] overflow-hidden"
      aria-hidden="true"
    >
      <motion.div
        style={
          isRevealed && !reduceMotion
            ? { x: scrollX, y: scrollY, opacity: scrollOpacity }
            : undefined
        }
        className="absolute inset-0 flex items-center justify-end pr-[2vw] sm:pr-[5vw] lg:pr-[7vw]"
      >
        <div
          ref={bodyRef}
          className="relative -mt-12 w-[310px] sm:w-[440px] lg:w-[560px]"
          style={{
            perspective: '1050px',
            mixBlendMode: 'screen',
            willChange: 'transform, opacity',
            opacity: reduceMotion && isRevealed ? 0.72 : 0,
            transform: reduceMotion
              ? 'rotate(-10deg) scale(1)'
              : 'translate3d(-44vw, 26vh, 0) rotate(-24deg) scale(0.42)',
          }}
        >
          <div
            ref={planeRef}
            className="relative w-full"
            style={{
              aspectRatio: '671 / 391',
              transformStyle: 'preserve-3d',
              transform: 'rotateX(16deg) rotateY(-18deg)',
              willChange: 'transform',
            }}
          >
            {/* Left wing half pivoting cleanly around exact thorax centerline (49.03%) */}
            <img
              ref={leftWingRef}
              src="/assets/butterfly.png"
              alt=""
              draggable={false}
              className="wing-half-left absolute inset-0 h-full w-full select-none object-contain"
              style={{
                filter: 'saturate(0.95) brightness(0.94)',
                opacity: 0.9,
              }}
            />

            {/* Right wing half pivoting cleanly around exact thorax centerline (49.03%) */}
            <img
              ref={rightWingRef}
              src="/assets/butterfly.png"
              alt=""
              draggable={false}
              className="wing-half-right absolute inset-0 h-full w-full select-none object-contain"
              style={{
                filter: 'saturate(0.95) brightness(0.94)',
                opacity: 0.9,
              }}
            />
          </div>
        </div>
      </motion.div>
    </div>
  )
}
