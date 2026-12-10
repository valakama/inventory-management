<template>
  <div class="mascot-layer">
    <div v-if="visible" ref="mascotEl" class="mascot">
      <!-- Soft ground shadow: scaled/faded by the loop while airborne, never flipped -->
      <div ref="shadowEl" class="shadow" aria-hidden="true"></div>

      <!-- Landing dust: re-created (keyed) on each landing so the CSS animation restarts -->
      <div v-if="dustKey > 0" :key="dustKey" class="dust" aria-hidden="true">
        <span style="--dx: -22px; --dy: -4px"></span>
        <span style="--dx: -12px; --dy: -11px"></span>
        <span style="--dx: 12px; --dy: -11px"></span>
        <span style="--dx: 22px; --dy: -4px"></span>
      </div>

      <!-- Sleepy "zzz" built from pixel squares -->
      <svg
        v-if="pose === 'sleep'"
        class="zzz"
        viewBox="0 0 30 20"
        width="30"
        height="20"
        shape-rendering="crispEdges"
        aria-hidden="true"
      >
        <g class="z z1" fill="#64748b">
          <rect x="0" y="9" width="4" height="1" /><rect x="3" y="10" width="1" height="1" />
          <rect x="2" y="11" width="1" height="1" /><rect x="1" y="12" width="1" height="1" />
          <rect x="0" y="13" width="4" height="1" />
        </g>
        <g class="z z2" fill="#64748b">
          <rect x="11" y="4" width="5" height="1" /><rect x="14" y="5" width="1" height="1" />
          <rect x="13" y="6" width="1" height="1" /><rect x="12" y="7" width="1" height="1" />
          <rect x="11" y="8" width="5" height="1" />
        </g>
        <g class="z z3" fill="#64748b">
          <rect x="21" y="0" width="6" height="1" /><rect x="25" y="1" width="1" height="1" />
          <rect x="24" y="2" width="1" height="1" /><rect x="23" y="3" width="1" height="1" />
          <rect x="22" y="4" width="1" height="1" /><rect x="21" y="5" width="6" height="1" />
        </g>
      </svg>

      <!-- Live region is always rendered while visible so screen readers pick up text changes -->
      <div
        class="bubble"
        :class="{ visible: bubbleVisible }"
        :style="{ left: bubbleLeft + 'px' }"
        aria-live="polite"
      >{{ bubbleVisible ? bubbleText : '' }}</div>

      <button
        type="button"
        class="mascot-hit"
        tabindex="-1"
        :aria-label="t('mascot.mascotLabel')"
        @click="onMascotClick"
      >
        <!--
          Decorative sprite on a 14x12 grid (1 cell = 4px). Its transform (hop, lean, squash,
          facing flip) is written by the animation loop; parts animate via CSS per pose class.
        -->
        <svg
          ref="spriteEl"
          class="sprite"
          :class="`pose-${pose}`"
          :width="SPRITE_W"
          :height="SPRITE_H"
          viewBox="0 0 14 12"
          shape-rendering="crispEdges"
          aria-hidden="true"
        >
          <!-- Legs are drawn first so the body overlaps them when sitting -->
          <g class="legs">
            <g class="leg leg-a">
              <rect x="3" y="8" width="2" height="3" fill="#c4623f" />
              <rect x="3" y="11" width="3" height="1" fill="#c4623f" />
            </g>
            <g class="leg leg-b">
              <rect x="9" y="8" width="2" height="3" fill="#c4623f" />
              <rect x="9" y="11" width="3" height="1" fill="#c4623f" />
            </g>
          </g>

          <g class="body-g">
            <!-- Ears sway with a delay behind the body bob (follow-through) -->
            <rect class="ear ear-l" x="3" y="0" width="2" height="1" fill="#c4623f" />
            <rect class="ear ear-r" x="9" y="0" width="2" height="1" fill="#c4623f" />
            <!-- Arms -->
            <rect class="arm arm-l" x="0" y="4" width="1" height="2" fill="#c4623f" />
            <rect class="arm arm-r" x="13" y="4" width="1" height="2" fill="#c4623f" />
            <!-- Body -->
            <rect x="2" y="1" width="10" height="7" fill="#d97757" />
            <rect x="1" y="2" width="12" height="5" fill="#d97757" />
            <!-- Shading -->
            <rect x="2" y="7" width="10" height="1" fill="#c4623f" />
            <rect x="1" y="6" width="1" height="1" fill="#c4623f" />
            <rect x="12" y="6" width="1" height="1" fill="#c4623f" />
            <!-- Mouth (yawn only) -->
            <rect class="mouth" x="6" y="5" width="2" height="2" fill="#7c2d12" />
            <!-- Eyes: outer group looks around, inner group blinks -->
            <g class="eyes-look">
              <g class="eyes-blink">
                <rect x="4" y="3" width="1" height="2" fill="#0f172a" />
                <rect x="9" y="3" width="1" height="2" fill="#0f172a" />
              </g>
            </g>
          </g>
        </svg>
      </button>
    </div>

    <button
      type="button"
      class="mascot-toggle"
      :class="{ on: active }"
      :aria-label="toggleLabel"
      :title="toggleLabel"
      :aria-pressed="active ? 'true' : 'false'"
      @click="toggle"
    >
      <!-- Tiny pixel critter icon, currentColor so it follows the slate palette -->
      <svg width="16" height="16" viewBox="0 0 14 12" shape-rendering="crispEdges" aria-hidden="true" fill="currentColor">
        <rect x="3" y="0" width="2" height="1" />
        <rect x="9" y="0" width="2" height="1" />
        <rect x="2" y="1" width="10" height="7" />
        <rect x="1" y="2" width="12" height="5" />
        <rect x="3" y="8" width="2" height="3" />
        <rect x="9" y="8" width="2" height="3" />
        <rect x="4" y="3" width="1" height="2" fill="#ffffff" />
        <rect x="9" y="3" width="1" height="2" fill="#ffffff" />
      </svg>
    </button>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useI18n } from '../composables/useI18n'

const { t } = useI18n()

const CELL = 4
const SPRITE_W = 14 * CELL
const SPRITE_H = 12 * CELL
const WALK = 60 // px/s
const RUN = 150 // px/s
const ACC = 320 // px/s^2, easing in and out of movement
const G = 1800 // px/s^2
const BUBBLE_MS = 3000
const BUBBLE_W = 200
const LINE_KEYS = ['one', 'two', 'three', 'four', 'five', 'six']
// Weighted idle behaviours
const IDLES = [['blink', 3], ['look', 3], ['wave', 2], ['sit', 2], ['stretch', 2], ['hop', 2], ['sleep', 1], ['jump', 2]]

// Reactive state (only things the template needs; changes a few times per second at most)
const active = ref(false) // button state (on/off)
const visible = ref(false) // sprite mounted (stays true while leaving)
const pose = ref('stand')
const bubbleVisible = ref(false)
const lineIndex = ref(0)
const bubbleLeft = ref(0)
const dustKey = ref(0)
const mascotEl = ref(null)
const spriteEl = ref(null)
const shadowEl = ref(null)

const toggleLabel = computed(() => (active.value ? t('mascot.hideLabel') : t('mascot.showLabel')))
const bubbleText = computed(() => t(`mascot.lines.${LINE_KEYS[lineIndex.value]}`))

// Non-reactive animation data: updated every frame, so kept out of refs
let x = 0
let dir = 1 // 1 = facing right, -1 = facing left
let speed = 0
let targetSpeed = 0
let h = 0 // height above the ground, px
let vy = 0 // vertical velocity, px/s (up is positive)
let sy = 1 // squash/stretch scale (vertical), driven by a spring
let svy = 0
let sTarget = 1
let bounces = 0
let landed = false
let leaving = false
let viewportW = 0
let rafId = 0
let lastTs = 0
let bubbleTimer = 0
let mouseX = null
let lastLook = 0
let lastFacing = 0
let act = { name: 'blink', t: 0, dur: 1, phase: 0 }
let reducedMotion = false
let motionQuery = null

const rand = (min, max) => min + Math.random() * (max - min)
const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi)
const maxX = () => Math.max(0, viewportW - SPRITE_W)

const pickIdle = (exclude) => {
  const pool = IDLES.filter(([n]) => n !== exclude)
  let r = Math.random() * pool.reduce((s, [, w]) => s + w, 0)
  for (const [name, w] of pool) {
    r -= w
    if (r <= 0) return name
  }
  return pool[0][0]
}

// Begin a behaviour. Locomotion speed always eases toward targetSpeed, never snaps.
const start = (name, extra = {}) => {
  act = { name, t: 0, dur: 0, phase: 0, ...extra }
  sTarget = 1
  targetSpeed = 0
  switch (name) {
    case 'walk':
      targetSpeed = extra.run ? RUN : WALK
      act.dur = extra.run ? rand(1.5, 2.5) : rand(2, 4.5)
      break
    case 'blink': act.dur = 1.6; break
    case 'look': act.dur = 2.4; act.look = Math.random() < 0.5 ? -1 : 1; break
    case 'wave': act.dur = 1.8; break
    case 'sit': act.dur = 4; break
    case 'stretch': act.dur = 1.8; break
    case 'sleep': act.dur = 5; break
    case 'jump': act.crouch = 0.22; act.v = 400; act.squat = 0.78; sTarget = act.squat; break
    case 'hop': act.crouch = 0.1; act.v = 260; act.squat = 0.88; sTarget = act.squat; break
    case 'leave-walk':
      act.noEdge = true
      dir = x + SPRITE_W / 2 < viewportW / 2 ? -1 : 1
      targetSpeed = RUN
      break
    default: break
  }
}

// Choose what to do after the current behaviour finishes
const next = () => {
  if (bubbleVisible.value) return start('hold')
  const r = Math.random()
  if (act.name === 'walk') {
    if (r < 0.7) return start(pickIdle())
    if (Math.random() < 0.3) dir = -dir
    return start('walk')
  }
  if (r < 0.65) {
    if (Math.random() < 0.3) dir = -dir
    return start('walk', { run: Math.random() < 0.2 })
  }
  return start(pickIdle(act.name))
}

const updateAction = (dt) => {
  act.t += dt
  switch (act.name) {
    case 'walk':
      if (act.phase === 0) {
        if (act.t >= act.dur) { act.phase = 1; targetSpeed = 0 } // decelerate before stopping
      } else if (speed < 4) {
        speed = 0
        next()
      }
      break
    case 'jump':
    case 'hop':
      if (act.phase === 0) {
        if (act.t >= act.crouch) { // anticipation done: take off with a stretch
          act.phase = 1
          vy = act.v
          sy = 1.25
          svy = 0
          sTarget = 1
        }
      } else if (act.phase === 1) {
        if (landed) { act.phase = 2; act.t2 = act.t }
      } else if (act.t - act.t2 >= 0.25) {
        next()
      }
      break
    case 'surprise':
      if (act.phase === 0) {
        if (h === 0 && vy === 0) { vy = 300; sy = 1.2; svy = 0 }
        act.phase = 1
      } else if (act.phase === 1) {
        if (landed) { act.phase = 2; act.t2 = act.t }
      } else if (act.t - act.t2 >= 0.25) {
        next()
      }
      break
    case 'drop':
      // Wait until the bounces settle, then rest a moment
      if (h === 0 && vy === 0 && act.t > 0.2) {
        act.g = (act.g || 0) + dt
        if (act.g > 0.3) next()
      } else {
        act.g = 0
      }
      break
    case 'hold':
      if (!bubbleVisible.value) next()
      break
    case 'leave-walk':
      if (x < -SPRITE_W - 4 || x > viewportW + 4) teardown()
      break
    case 'leave-wave':
      if (act.t >= 1.4) {
        const o = 1 - (act.t - 1.4) / 0.5
        if (mascotEl.value) mascotEl.value.style.opacity = String(Math.max(o, 0))
        if (o <= 0) teardown()
      }
      break
    default:
      if (act.t >= act.dur) next()
  }
}

const locomotion = (dt) => {
  let target = targetSpeed
  if (!act.noEdge) {
    // Brake so we arrive at the edge slowly instead of hitting it at full speed
    const dist = dir > 0 ? maxX() - x : x
    target = Math.min(target, Math.sqrt(2 * ACC * Math.max(dist, 0)) + 10)
  }
  speed += clamp(target - speed, -ACC * dt, ACC * dt)
  x += dir * speed * dt
  if (!act.noEdge) {
    if (x <= 0) { x = 0; dir = 1; speed = 0 } // turn around at the edges
    else if (x >= maxX()) { x = maxX(); dir = -1; speed = 0 }
  }
}

const vertical = (dt) => {
  if (h > 0 || vy !== 0) {
    vy -= G * dt
    h += vy * dt
    if (h <= 0) {
      const impact = -vy
      h = 0
      if (act.name === 'drop' && impact > 260 && bounces < 2) {
        vy = impact * 0.36 // damped bounce when dropping in
        bounces++
      } else {
        vy = 0
      }
      sy = clamp(1 - impact / 1500, 0.68, 1) // squash on landing
      svy = 0
      if (impact > 180) dustKey.value++
      landed = true
    }
  }
  // Spring pulls the squash/stretch scale back to its target with a little overshoot
  svy += (300 * (sTarget - sy) - 20 * svy) * dt
  sy = clamp(sy + svy * dt, 0.6, 1.4)
}

// Pose drives which CSS animations run on the sprite parts
const poseFor = () => {
  switch (act.name) {
    case 'wave':
    case 'leave-wave': return 'wave'
    case 'stretch': return 'stretch'
    case 'sleep': return 'sleep'
    case 'surprise': return 'surprised'
    case 'sit': return act.t > 2 && act.t < 3.3 ? 'yawn' : 'sit'
    default: break
  }
  if (h > 1) return 'air'
  if (speed > 110) return 'run'
  if (speed > 8) return 'walk'
  return 'stand'
}

const lookTarget = () => {
  if (act.name === 'look') return act.t < 1.2 ? act.look : -act.look
  if (speed > 8 || h > 1 || mouseX === null) return 0
  const dx = mouseX - (x + SPRITE_W / 2)
  return Math.abs(dx) > 40 && Math.abs(dx) < 700 ? Math.sign(dx) : 0
}

const render = () => {
  const m = mascotEl.value
  const s = spriteEl.value
  if (!m || !s) return
  m.style.transform = `translate3d(${Math.round(x)}px, 0, 0)`
  const lean = dir * clamp(speed / RUN, 0, 1) * 7 // lean into the direction of travel
  const sx = 1 + (1 - sy) * 0.8
  s.style.transform = `translateY(${(-h).toFixed(1)}px) rotate(${lean.toFixed(2)}deg) scale(${(dir * sx).toFixed(3)}, ${sy.toFixed(3)})`
  if (shadowEl.value) {
    const k = Math.min(h / 90, 1)
    shadowEl.value.style.transform = `scale(${(1 - 0.5 * k).toFixed(3)})`
    shadowEl.value.style.opacity = (1 - 0.6 * k).toFixed(2)
  }
  if (dir !== lastFacing) {
    lastFacing = dir
    s.dataset.facing = dir > 0 ? 'right' : 'left'
  }
}

const tick = (ts) => {
  rafId = requestAnimationFrame(tick)
  // Clamp dt so a stalled frame does not teleport the sprite
  const dt = Math.min((ts - (lastTs || ts)) / 1000, 0.033)
  lastTs = ts
  updateAction(dt)
  if (!rafId) return // torn down by the action
  locomotion(dt)
  vertical(dt)
  const p = poseFor()
  if (p !== pose.value) pose.value = p
  // Eyes follow the cursor when standing still; --look is in sprite space, so undo the flip
  const look = lookTarget() * dir
  if (look !== lastLook && spriteEl.value) {
    lastLook = look
    spriteEl.value.style.setProperty('--look', String(look))
  }
  render()
  landed = false
}

const startLoop = () => {
  if (rafId || reducedMotion) return
  lastTs = 0
  rafId = requestAnimationFrame(tick)
}

const stopLoop = () => {
  if (rafId) cancelAnimationFrame(rafId)
  rafId = 0
}

const clearBubbleTimer = () => {
  if (bubbleTimer) clearTimeout(bubbleTimer)
  bubbleTimer = 0
}

const updateBubbleOffset = () => {
  // Keep the bubble fully inside the viewport: its left edge is relative to the sprite
  const desired = SPRITE_W / 2 - BUBBLE_W / 2
  const minLeft = -x + 8
  const maxLeft = viewportW - x - BUBBLE_W - 8
  bubbleLeft.value = Math.min(Math.max(desired, minLeft), Math.max(minLeft, maxLeft))
}

const onResize = () => {
  viewportW = document.documentElement.clientWidth
  x = Math.min(x, maxX())
  if (reducedMotion) x = Math.max(0, maxX() - 24)
  render()
  if (bubbleVisible.value) updateBubbleOffset()
}

// Only stores the coordinate; the loop samples it, so this is effectively throttled
const onPointerMove = (e) => { mouseX = e.clientX }

const onVisibility = () => {
  if (!visible.value) return
  if (document.hidden) stopLoop()
  else startLoop()
}

const attachListeners = () => {
  window.addEventListener('resize', onResize)
  window.addEventListener('pointermove', onPointerMove, { passive: true })
}

const detachListeners = () => {
  window.removeEventListener('resize', onResize)
  window.removeEventListener('pointermove', onPointerMove)
}

const resetMotion = () => {
  speed = 0; targetSpeed = 0; h = 0; vy = 0; sy = 1; svy = 0; sTarget = 1; lastLook = 0
}

const teardown = () => {
  stopLoop()
  clearBubbleTimer()
  detachListeners()
  bubbleVisible.value = false
  leaving = false
  visible.value = false
  pose.value = 'stand'
}

const onMotionChange = (e) => {
  reducedMotion = e.matches
  if (!visible.value) return
  if (reducedMotion) {
    if (leaving) return teardown()
    stopLoop()
    resetMotion()
    pose.value = 'stand'
    x = Math.max(0, maxX() - 24)
    render()
  } else if (!leaving) {
    start('walk')
    startLoop()
  }
}

const onMascotClick = () => {
  if (leaving) return
  // Pick a different line than the last one
  let n = Math.floor(Math.random() * LINE_KEYS.length)
  if (n === lineIndex.value) n = (n + 1) % LINE_KEYS.length
  lineIndex.value = n
  updateBubbleOffset()
  bubbleVisible.value = true
  clearBubbleTimer()
  bubbleTimer = setTimeout(() => {
    bubbleVisible.value = false
    bubbleTimer = 0
  }, BUBBLE_MS)
  // Surprised hop (the loop switches to "hold" afterwards while the bubble is up)
  if (!reducedMotion && act.name !== 'drop' && h === 0 && vy === 0) start('surprise')
}

const activate = async () => {
  active.value = true
  leaving = false
  viewportW = document.documentElement.clientWidth
  resetMotion()
  bounces = 0
  dir = Math.random() < 0.5 ? 1 : -1
  lastFacing = 0
  if (reducedMotion) {
    // Static: stand at the bottom, no loop
    x = Math.max(0, maxX() - 24)
    pose.value = 'stand'
    start('blink')
  } else {
    x = rand(0.1, 0.7) * maxX()
    h = Math.min(window.innerHeight * 0.8, 600) // drop in from above
    start('drop')
  }
  visible.value = true
  await nextTick()
  if (!active.value || !mascotEl.value) return
  mascotEl.value.style.opacity = '1'
  render()
  attachListeners()
  startLoop()
}

const deactivate = () => {
  active.value = false
  clearBubbleTimer()
  bubbleVisible.value = false
  if (!visible.value) return
  if (reducedMotion || !rafId) return teardown()
  // Leave gracefully: run off the nearest edge, or wave goodbye and fade out
  leaving = true
  start(Math.random() < 0.5 ? 'leave-walk' : 'leave-wave')
}

const toggle = () => (active.value ? deactivate() : activate())

onMounted(() => {
  motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)')
  reducedMotion = motionQuery.matches
  motionQuery.addEventListener('change', onMotionChange)
  document.addEventListener('visibilitychange', onVisibility)
})

onBeforeUnmount(() => {
  stopLoop()
  clearBubbleTimer()
  detachListeners()
  document.removeEventListener('visibilitychange', onVisibility)
  if (motionQuery) motionQuery.removeEventListener('change', onMotionChange)
})
</script>

<style scoped>
/* z-index 500: above page content (header 100) but below every modal-overlay (1000-2000) */
.mascot-layer {
  position: fixed;
  inset: 0;
  z-index: 500;
  pointer-events: none;
}

.mascot-toggle {
  position: absolute;
  right: 16px;
  bottom: 16px;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  background: #ffffff;
  color: #64748b;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
  cursor: pointer;
  opacity: 0.7;
  pointer-events: auto;
  transition: opacity 0.15s, color 0.15s, border-color 0.15s;
}

.mascot-toggle:hover,
.mascot-toggle.on {
  opacity: 1;
  color: #0f172a;
  border-color: #64748b;
}

.mascot-toggle:focus-visible {
  opacity: 1;
  outline: 2px solid #0f172a;
  outline-offset: 2px;
}

/* Walking lane sits above the trigger button (16px + 32px + 8px gap) */
.mascot {
  position: absolute;
  left: 0;
  bottom: 56px;
  width: 56px;
  height: 48px;
  will-change: transform, opacity;
}

.mascot-hit {
  display: block;
  padding: 0;
  margin: 0;
  background: none;
  border: none;
  cursor: pointer;
  pointer-events: auto;
  line-height: 0;
  font: inherit;
}

.sprite {
  display: block;
  overflow: visible;
  transform-origin: 50% 100%;
  will-change: transform;
  /* leg/bob cycle length; run overrides below */
  --cycle: 0.6s;
}

.shadow {
  position: absolute;
  left: 8px;
  bottom: -3px;
  width: 40px;
  height: 6px;
  border-radius: 50%;
  background: rgba(15, 23, 42, 0.18);
  pointer-events: none;
}

/* Landing dust: four pixel squares that drift out and fade in stepped frames */
.dust {
  position: absolute;
  left: 26px;
  bottom: 0;
  width: 4px;
  height: 4px;
  pointer-events: none;
}

.dust span {
  position: absolute;
  left: 0;
  bottom: 0;
  width: 4px;
  height: 4px;
  background: #cbd5e1;
  opacity: 0;
  animation: puff 0.45s steps(5) forwards;
}

@keyframes puff {
  0% { transform: translate(0, 0); opacity: 0.9; }
  100% { transform: translate(var(--dx), var(--dy)); opacity: 0; }
}

.zzz {
  position: absolute;
  left: 36px;
  bottom: 42px;
  pointer-events: none;
  overflow: visible;
}

.zzz .z {
  opacity: 0;
  animation: zfloat 2s linear infinite;
}
.zzz .z2 { animation-delay: 0.6s; }
.zzz .z3 { animation-delay: 1.2s; }

@keyframes zfloat {
  0% { opacity: 0; transform: translateY(4px); }
  25% { opacity: 1; }
  100% { opacity: 0; transform: translateY(-4px); }
}

.bubble {
  position: absolute;
  bottom: 100%;
  margin-bottom: 24px;
  width: 200px;
  box-sizing: border-box;
  padding: 8px 10px;
  background: #ffffff;
  color: #0f172a;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 2px 6px rgba(15, 23, 42, 0.12);
  font-size: 0.8125rem;
  line-height: 1.4;
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transition: opacity 0.15s;
}

.bubble.visible {
  opacity: 1;
  visibility: visible;
}

/* ---- Sprite parts. Units below are SVG user units (1 unit = 4px) ---- */
.body-g {
  transform-origin: 7px 12px;
  transition: transform 0.15s ease-out;
}

.eyes-look {
  transform: translateX(calc(var(--look, 0) * 1px));
}

.eyes-blink {
  transform-origin: 7px 4px;
  animation: blink 3.4s infinite;
}

@keyframes blink {
  0%, 94%, 100% { transform: scaleY(1); }
  96% { transform: scaleY(0.1); }
}

.mouth { display: none; }

/* Walk and run share the cycle; run is faster with a stronger lean (set in JS) */
.pose-run { --cycle: 0.32s; }

/* Legs: four held frames per cycle (forward, passing, back, lifted passing), offset between legs */
.pose-walk .leg,
.pose-run .leg {
  animation: leg-cycle var(--cycle) steps(1, end) infinite;
}

.pose-walk .leg-b,
.pose-run .leg-b {
  animation-delay: calc(var(--cycle) / -2);
}

@keyframes leg-cycle {
  0% { transform: translate(1px, 0); }
  25% { transform: translate(0, 0); }
  50% { transform: translate(-1px, 0); }
  75% { transform: translate(0, -1px); }
}

/* Body bobs up on each passing frame (twice per cycle) */
.pose-walk .body-g,
.pose-run .body-g {
  animation: bob var(--cycle) ease-in-out infinite;
}

@keyframes bob {
  0%, 50%, 100% { transform: translateY(0); }
  25%, 75% { transform: translateY(-0.5px); }
}

/* Ears and arms lag behind the body (delay = follow-through) */
.pose-walk .ear,
.pose-run .ear {
  animation: ear-sway var(--cycle) ease-in-out infinite;
  animation-delay: calc(var(--cycle) * 0.15);
}

@keyframes ear-sway {
  0%, 50%, 100% { transform: translateY(0); }
  25%, 75% { transform: translateY(0.5px); }
}

.pose-walk .arm-l,
.pose-run .arm-l {
  animation: arm-swing var(--cycle) ease-in-out infinite;
  animation-delay: calc(var(--cycle) * 0.1);
}

.pose-walk .arm-r,
.pose-run .arm-r {
  animation: arm-swing var(--cycle) ease-in-out infinite;
  animation-delay: calc(var(--cycle) * -0.4);
}

@keyframes arm-swing {
  0%, 100% { transform: translateY(-0.5px); }
  50% { transform: translateY(0.5px); }
}

/* Airborne: legs tucked, arms and ears up */
.pose-air .legs { transform: translateY(-1px); }
.pose-air .arm { transform: translateY(-1px); }
.pose-air .ear { transform: translateY(0.5px); }

/* Surprised: wide eyes, arms up */
.pose-surprised .eyes-blink { animation: none; transform: scaleY(1.4); }
.pose-surprised .arm { transform: translateY(-1.5px); }
.pose-surprised .ear { transform: translateY(-0.5px); }
.pose-surprised .legs { transform: translateY(-1px); }

/* Wave: front arm raised and flicking */
.pose-wave .arm-r {
  animation: wave 0.35s steps(1) infinite alternate;
}

@keyframes wave {
  from { transform: translate(0, -2px); }
  to { transform: translate(1px, -2px); }
}

/* Sit, yawn, sleep: body sinks onto the feet */
.pose-sit .body-g,
.pose-yawn .body-g,
.pose-sleep .body-g {
  transform: translateY(2px);
}

.pose-yawn .mouth { display: block; }
.pose-yawn .eyes-blink,
.pose-sleep .eyes-blink {
  animation: none;
  transform: scaleY(0.15);
}

.pose-sleep .body-g {
  animation: breathe 2.4s ease-in-out infinite;
}

@keyframes breathe {
  0%, 100% { transform: translateY(2px) scaleY(1); }
  50% { transform: translateY(2px) scaleY(1.04); }
}

/* Stretch: tall, arms overhead */
.pose-stretch .body-g {
  animation: stretch 1.8s ease-in-out both;
}

.pose-stretch .arm { transform: translateY(-2px); }

@keyframes stretch {
  0%, 100% { transform: scale(1, 1); }
  30%, 70% { transform: scale(0.92, 1.18); }
}

@media (prefers-reduced-motion: reduce) {
  .sprite,
  .sprite *,
  .zzz *,
  .bubble,
  .mascot-toggle {
    animation: none !important;
    transition: none !important;
  }

  .dust,
  .zzz {
    display: none;
  }
}
</style>
