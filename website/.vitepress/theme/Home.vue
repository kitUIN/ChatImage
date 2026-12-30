<script setup>
import { ArrowRight, ArrowUpRight, Braces, CircleHelp, Image, Server, Sparkles, Zap } from '@lucide/vue'
import { useDocs } from './useDocs.mjs'

const { meta, t, url, version } = useDocs()
</script>

<template>
  <main id="main" class="landing">
    <div class="hero-backdrop" aria-hidden="true"></div>
    <section class="frame hero">
      <a class="edition-pill" :href="url('releases')">
        <Sparkles :size="13"/>
        <span>ChatImage v{{ version }}{{ meta.preview ? t(' · 演示版', ' · Demo') : '' }}</span>
        <span class="dot" aria-hidden="true"></span>
        <span class="platforms">Fabric · Forge · NeoForge · Bukkit</span>
      </a>
      <div class="icon-frame">
        <img class="mod-icon" src="/media/logo.png" width="120" height="120" alt="">
      </div>
      <h1>ChatImage</h1>
      <p class="tagline">{{ t('在 Minecraft 聊天栏里分享图片、GIF 和动态 WebP', 'Share images, GIFs and animated WebP in Minecraft chat') }}</p>
      <div class="actions">
        <a class="primary" :href="url('guide.network-images')">{{ t('发送第一张图片', 'Send your first image') }} <ArrowRight :size="16"/></a>
        <a :href="url('start.install')">{{ t('查看安装要求', 'Installation') }}</a>
      </div>
      <nav class="shortcuts" :aria-label="t('常用入口', 'Quick links')">
        <a :href="url('start.quick')"><Zap :size="14"/>{{ t('快速开始', 'Quick start') }}</a>
        <a :href="url('guide.local-images')"><Image :size="14"/>{{ t('本地图片', 'Local images') }}</a>
        <a :href="url('guide.cicode')"><Braces :size="14"/>CICode</a>
        <a :href="url('server.setup')"><Server :size="14"/>{{ t('服务器设置', 'Server setup') }}</a>
        <a :href="url('faq')"><CircleHelp :size="14"/>{{ t('常见问题', 'Troubleshooting') }}</a>
      </nav>
    </section>
    <footer class="frame">
      <span>v{{ version }}{{ meta.preview ? t(' 演示版', ' demo') : '' }} · MIT License</span>
      <nav :aria-label="t('下载与源码', 'Downloads and source')">
        <a href="https://modrinth.com/mod/chatimage">Modrinth <ArrowUpRight :size="14"/></a>
        <a href="https://www.curseforge.com/minecraft/mc-mods/chatimage">CurseForge <ArrowUpRight :size="14"/></a>
        <a href="https://github.com/kitUIN/ChatImage">GitHub <ArrowUpRight :size="14"/></a>
      </nav>
    </footer>
  </main>
</template>

<style scoped>
.landing {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: calc(100svh - 65px);
  overflow-x: clip;
}
.hero-backdrop {
  position: absolute;
  inset: 0 0 auto 0;
  height: min(640px, 85vh);
  pointer-events: none;
  background:
    radial-gradient(640px 320px at 50% 18%, rgba(8, 118, 82, 0.1), transparent 72%),
    radial-gradient(rgba(8, 118, 82, 0.15) 1px, transparent 1px);
  background-size: auto, 24px 24px;
  mask-image: radial-gradient(ellipse 72% 68% at 50% 30%, #000 18%, transparent 82%);
  -webkit-mask-image: radial-gradient(ellipse 72% 68% at 50% 30%, #000 18%, transparent 82%);
}
:global(html.dark) .hero-backdrop {
  background:
    radial-gradient(660px 340px at 50% 18%, rgba(50, 196, 144, 0.14), transparent 72%),
    radial-gradient(rgba(50, 196, 144, 0.16) 1px, transparent 1px);
  background-size: auto, 24px 24px;
}
.hero {
  position: relative;
  margin-block: auto;
  padding-block: clamp(44px, 7vh, 88px);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}
.edition-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 14px;
  margin-bottom: 26px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--line);
  box-shadow: var(--shadow-xs);
  font-size: 12.5px;
  font-weight: 560;
  color: var(--ink-2);
  transition: border-color 0.16s var(--ease), color 0.16s var(--ease), box-shadow 0.16s var(--ease);
}
.edition-pill svg { color: var(--brand); flex-shrink: 0 }
.edition-pill .dot { width: 3px; height: 3px; border-radius: 50%; background: var(--line-strong) }
.edition-pill .platforms { color: var(--muted); font-weight: 500 }
.edition-pill:hover { border-color: rgba(8, 118, 82, 0.4); color: var(--brand); box-shadow: var(--shadow-sm) }

.icon-frame {
  padding: 10px;
  border-radius: 28px;
  background: var(--surface);
  border: 1px solid var(--line);
  box-shadow: 0 2px 6px rgba(13, 42, 32, 0.05), 0 18px 40px -14px rgba(8, 118, 82, 0.22);
  transition: transform 0.24s var(--ease), box-shadow 0.24s var(--ease);
}
.icon-frame:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 10px rgba(13, 42, 32, 0.07), 0 22px 46px -14px rgba(8, 118, 82, 0.28);
}
.mod-icon {
  display: block;
  border-radius: 20px;
  image-rendering: pixelated;
}

h1 {
  font-size: clamp(42px, 5.6vw, 66px);
  font-weight: 780;
  line-height: 1.08;
  letter-spacing: -0.035em;
  color: var(--ink-1);
  margin: 26px 0 12px;
}
.tagline {
  max-width: 560px;
  color: var(--muted);
  font-size: clamp(16px, 1.8vw, 19.5px);
  line-height: 1.6;
  margin: 0;
}

.actions, nav, footer {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
}
a {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.actions {
  margin-top: 30px;
  gap: 12px;
}
.actions a {
  padding: 11px 22px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-md);
  background: var(--surface);
  color: var(--ink-1);
  font-size: 14.5px;
  font-weight: 600;
  box-shadow: var(--shadow-xs);
  transition: transform 0.16s var(--ease), border-color 0.16s var(--ease), color 0.16s var(--ease), background 0.16s var(--ease), box-shadow 0.16s var(--ease);
}
.actions a:hover {
  border-color: var(--brand);
  color: var(--brand);
  box-shadow: var(--shadow-sm);
  transform: translateY(-1px);
}
.actions .primary {
  gap: 8px;
  background: var(--brand-solid);
  border-color: var(--brand-solid);
  color: #fff;
  box-shadow: 0 1px 2px rgba(6, 97, 67, 0.25), 0 8px 20px -6px rgba(8, 118, 82, 0.42);
}
.actions .primary:hover {
  background: var(--brand-solid-hover);
  border-color: var(--brand-solid-hover);
  color: #fff;
  box-shadow: 0 2px 4px rgba(6, 97, 67, 0.28), 0 12px 24px -6px rgba(8, 118, 82, 0.48);
}
.actions .primary svg {
  transition: transform 0.16s var(--ease);
}
.actions .primary:hover svg {
  transform: translateX(2px);
}

.shortcuts {
  margin: 34px auto 0;
  gap: 8px;
}
.shortcuts a {
  gap: 6px;
  padding: 7px 13px;
  border-radius: 999px;
  background: var(--surface);
  border: 1px solid var(--line);
  color: var(--ink-2);
  font-size: 13px;
  font-weight: 540;
  transition: border-color 0.15s var(--ease), background 0.15s var(--ease), color 0.15s var(--ease), box-shadow 0.15s var(--ease);
}
.shortcuts a svg {
  color: var(--brand);
  opacity: 0.78;
}
.shortcuts a:hover {
  background: var(--surface);
  border-color: rgba(8, 118, 82, 0.38);
  color: var(--brand);
  box-shadow: var(--shadow-xs);
}
.shortcuts a:hover svg {
  opacity: 1;
}

footer {
  position: relative;
  justify-content: space-between;
  border-top: 1px solid var(--line);
  padding: 20px 0;
  color: var(--muted);
  font-size: 13.5px;
  gap: 10px 24px;
}
footer nav {
  gap: 8px 20px;
}
footer a {
  color: var(--muted);
  transition: color 0.15s var(--ease);
}
footer a:hover {
  color: var(--brand);
}
footer a svg {
  opacity: 0.65;
  transition: transform 0.15s var(--ease), opacity 0.15s var(--ease);
}
footer a:hover svg {
  opacity: 1;
  transform: translate(1px, -1px);
}

@media (max-width: 660px) {
  .landing { min-height: calc(100svh - 57px) }
  .hero { padding-block: 36px 44px }
  .edition-pill { margin-bottom: 20px; padding: 4px 12px; font-size: 12px }
  .edition-pill .dot, .edition-pill .platforms { display: none }
  .icon-frame { padding: 8px; border-radius: 24px }
  .mod-icon { width: 96px; height: 96px; border-radius: 17px }
  h1 { margin: 20px 0 10px }
  .actions { margin-top: 24px; gap: 8px }
  .actions a { padding: 10px 16px; font-size: 14px }
  .shortcuts { margin-top: 26px; gap: 7px; max-width: 320px }
  .shortcuts a { padding: 6px 11px; font-size: 12.5px }
  footer { flex-direction: column-reverse; padding: 18px 0 }
  footer nav { gap: 8px 16px }
}
</style>
