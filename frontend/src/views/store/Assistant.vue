<script setup>
import { ref, nextTick, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useConfig } from "@/stores/config";

const config = useConfig();
const router = useRouter();

// Base URL of the RAG assistant service (Oracle VM + Caddy). Set at build time.
const ASSISTANT_URL = (import.meta.env.VITE_ASSISTANT_URL || "").replace(/\/$/, "");

const WELCOME =
  "Hello Dear 👋 I'm AWEsome, Arman Wellness Enterprise's chat assistant. I help you find health and wellness products for your conditions.";

const messages = ref([{ role: "assistant", content: WELCOME, products: [] }]);
const input = ref("");
const sending = ref(false);
const scroller = ref(null);

const suggestions = [
  "A morning routine for oily skin",
  "Something for a headache & body pain",
  "Vitamins to boost my energy",
  "My child has a cough",
];

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG");

async function scrollDown() {
  await nextTick();
  if (scroller.value) scroller.value.scrollTop = scroller.value.scrollHeight;
}

function openProduct(p) {
  router.push({ name: "product", params: { id: p.id } });
}

async function send(text) {
  const content = (text ?? input.value).trim();
  if (!content || sending.value) return;
  messages.value.push({ role: "user", content, products: [] });
  input.value = "";
  sending.value = true;
  scrollDown();

  if (!ASSISTANT_URL) {
    messages.value.push({
      role: "assistant",
      content:
        "I'm not fully set up yet. Please call us on " +
        (config.store?.phone || "our store number") + " and we'll gladly help. 🙏",
      products: [],
    });
    sending.value = false;
    scrollDown();
    return;
  }

  const history = messages.value.map((m) => ({ role: m.role, content: m.content }));
  try {
    const res = await fetch(`${ASSISTANT_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: history }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    messages.value.push({
      role: "assistant",
      content: data.reply || "…",
      products: data.products || [],
    });
  } catch (e) {
    messages.value.push({
      role: "assistant",
      content:
        "Sorry, I couldn't reach the assistant just now. Please try again shortly, or call us on " +
        (config.store?.phone || "our store number") + ". 🙏",
      products: [],
    });
  } finally {
    sending.value = false;
    scrollDown();
  }
}

onMounted(scrollDown);
</script>

<template>
  <div class="awe">
    <div class="awe-card">
      <span class="blob b1" aria-hidden="true"></span>
      <span class="blob b2" aria-hidden="true"></span>
      <span class="blob b3" aria-hidden="true"></span>

      <!-- Header -->
      <header class="awe-head">
        <div class="awe-avatar">
          <span class="orb"></span>
          <span class="spark">✨</span>
        </div>
        <div class="awe-id">
          <div class="awe-name">AWE<span>some</span></div>
          <div class="awe-status"><i class="dot"></i> Arman Wellness Assistant · online</div>
        </div>
        <div class="awe-brand"><img src="/logo.png" alt="Arman Wellness Enterprise" /></div>
      </header>

      <!-- Messages -->
      <div ref="scroller" class="awe-body">
        <div v-for="(m, i) in messages" :key="i" class="row" :class="m.role">
          <div v-if="m.role === 'assistant'" class="mini-orb" aria-hidden="true"></div>
          <div class="bubble" :class="m.role">
            <p class="text">{{ m.content }}</p>
            <div v-if="m.products && m.products.length" class="recs">
              <button v-for="p in m.products" :key="p.id" class="rec" @click="openProduct(p)">
                <img v-if="p.image" :src="p.image" :alt="p.name" class="rec-img" />
                <div v-else class="rec-img rec-ph">🧴</div>
                <div class="rec-info">
                  <div class="rec-name">{{ p.name }}</div>
                  <div class="rec-meta">
                    <strong>{{ money(p.price) }}</strong>
                    <span v-if="!p.in_stock" class="rec-out">Out of stock</span>
                  </div>
                </div>
                <span class="rec-go">→</span>
              </button>
            </div>
          </div>
        </div>

        <div v-if="sending" class="row assistant">
          <div class="mini-orb" aria-hidden="true"></div>
          <div class="bubble assistant typing"><span></span><span></span><span></span></div>
        </div>
      </div>

      <!-- Suggestions -->
      <div v-if="messages.length <= 1" class="chips">
        <button v-for="s in suggestions" :key="s" class="chip" @click="send(s)">{{ s }}</button>
      </div>

      <!-- Input -->
      <form class="awe-input" @submit.prevent="send()">
        <input
          v-model="input"
          placeholder="Describe your condition, symptom or goal…"
          :disabled="sending"
          autocomplete="off"
        />
        <button type="submit" :disabled="sending || !input.trim()" aria-label="Send">
          <svg viewBox="0 0 24 24"><path d="M4 12l16-8-6 16-3-6-7-2z" /></svg>
        </button>
      </form>
      <p class="disclaimer">
        AWEsome helps you find products and isn't a substitute for medical advice. For serious
        symptoms, please consult a pharmacist or doctor, or call
        <a :href="`tel:${config.store?.phone}`">{{ config.store?.phone }}</a>.
      </p>
    </div>
  </div>
</template>

<style scoped>
.awe { max-width: 820px; margin: 0 auto; }
.awe-card {
  position: relative; display: flex; flex-direction: column; overflow: hidden;
  height: min(78vh, 760px);
  border-radius: 26px; background: #fff;
  border: 1px solid var(--line);
  box-shadow: 0 30px 70px rgba(3, 105, 161, 0.16);
}

/* Decorative colour blobs */
.blob { position: absolute; border-radius: 50%; filter: blur(60px); opacity: 0.5; z-index: 0; pointer-events: none; }
.b1 { width: 240px; height: 240px; background: #bae6fd; top: 90px; left: -70px; }
.b2 { width: 220px; height: 220px; background: #ddd6fe; bottom: 120px; right: -60px; }
.b3 { width: 180px; height: 180px; background: #a7f3d0; bottom: -40px; left: 30%; opacity: 0.35; }

/* Header */
.awe-head {
  position: relative; z-index: 2; display: flex; align-items: center; gap: 13px;
  padding: 15px 18px; color: #fff;
  background: linear-gradient(120deg, #075985, #4f46e5 55%, #0ea5e9);
  background-size: 180% 180%; animation: shift 12s ease infinite;
}
@keyframes shift { 0%, 100% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } }

.awe-avatar { position: relative; width: 46px; height: 46px; flex-shrink: 0; }
.awe-avatar::before { content: ""; position: absolute; inset: -4px; border-radius: 50%; border: 2px solid rgba(255, 255, 255, 0.55); animation: pulse 2.4s ease-out infinite; }
@keyframes pulse { 0% { transform: scale(1); opacity: 0.6; } 100% { transform: scale(1.5); opacity: 0; } }
.orb { position: absolute; inset: 0; border-radius: 50%; background: conic-gradient(from 0deg, #38bdf8, #6366f1, #14b8a6, #38bdf8); animation: spin 6s linear infinite; box-shadow: 0 6px 16px rgba(79, 70, 229, 0.45); }
.orb::after { content: ""; position: absolute; inset: 5px; border-radius: 50%; background: radial-gradient(circle at 32% 30%, #ffffff, #e0f2fe); }
.spark { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; font-size: 1.15rem; z-index: 1; }
@keyframes spin { to { transform: rotate(360deg); } }

.awe-id { flex: 1; min-width: 0; }
.awe-name { font-family: var(--font-head); font-weight: 800; font-size: 1.25rem; letter-spacing: 0.3px; line-height: 1.1; }
.awe-name span { font-weight: 600; opacity: 0.82; }
.awe-status { font-size: 0.76rem; opacity: 0.9; display: flex; align-items: center; gap: 6px; }
.awe-status .dot { width: 7px; height: 7px; border-radius: 50%; background: #4ade80; box-shadow: 0 0 0 0 rgba(74, 222, 128, 0.7); animation: live 1.8s infinite; }
@keyframes live { 0% { box-shadow: 0 0 0 0 rgba(74, 222, 128, 0.6); } 70% { box-shadow: 0 0 0 6px rgba(74, 222, 128, 0); } }
.awe-brand { width: 40px; height: 40px; border-radius: 12px; background: #fff; display: flex; align-items: center; justify-content: center; flex-shrink: 0; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12); }
.awe-brand img { width: 34px; height: 34px; object-fit: contain; }

/* Messages */
.awe-body { position: relative; z-index: 2; flex: 1; overflow-y: auto; padding: 22px 18px; display: flex; flex-direction: column; gap: 15px; }
.row { display: flex; align-items: flex-end; gap: 9px; animation: rise 0.32s ease both; }
.row.user { justify-content: flex-end; }
@keyframes rise { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
.mini-orb { width: 26px; height: 26px; border-radius: 50%; flex-shrink: 0; background: conic-gradient(from 0deg, #38bdf8, #6366f1, #14b8a6, #38bdf8); box-shadow: 0 2px 6px rgba(79, 70, 229, 0.35); }
.mini-orb::after { content: "✨"; display: flex; align-items: center; justify-content: center; height: 100%; font-size: 0.7rem; }

.bubble { max-width: 84%; padding: 12px 15px; border-radius: 18px; font-size: 0.95rem; line-height: 1.5; }
.bubble.assistant { background: #fff; border: 1px solid var(--line); border-bottom-left-radius: 5px; color: var(--ink); box-shadow: 0 4px 14px rgba(2, 30, 60, 0.05); }
.bubble.user { background: linear-gradient(135deg, var(--sky-500), var(--sky-600)); color: #fff; border-bottom-right-radius: 5px; box-shadow: 0 6px 16px rgba(2, 132, 199, 0.28); }
.text { margin: 0; white-space: pre-wrap; }

/* Product recommendation cards */
.recs { display: flex; flex-direction: column; gap: 8px; margin-top: 11px; }
.rec { display: flex; align-items: center; gap: 11px; width: 100%; text-align: left; background: linear-gradient(#fff, #fff) padding-box, linear-gradient(135deg, #bae6fd, #ddd6fe) border-box; border: 1px solid transparent; border-radius: 14px; padding: 9px; cursor: pointer; transition: transform 0.14s, box-shadow 0.14s; }
.rec:hover { transform: translateY(-2px); box-shadow: 0 10px 22px rgba(2, 132, 199, 0.16); }
.rec-img { width: 48px; height: 48px; border-radius: 10px; object-fit: contain; background: #f1f5f9; flex-shrink: 0; }
.rec-ph { display: flex; align-items: center; justify-content: center; font-size: 1.35rem; }
.rec-info { flex: 1; min-width: 0; }
.rec-name { font-weight: 600; font-size: 0.87rem; color: var(--ink); }
.rec-meta { display: flex; gap: 8px; align-items: center; font-size: 0.85rem; color: var(--sky-700); margin-top: 2px; }
.rec-out { color: var(--red); font-size: 0.72rem; }
.rec-go { color: var(--sky-500); font-weight: 700; font-size: 1.1rem; }

/* Typing */
.typing { display: flex; gap: 5px; align-items: center; }
.typing span { width: 7px; height: 7px; border-radius: 50%; background: var(--sky-400); animation: blink 1.2s infinite both; }
.typing span:nth-child(2) { animation-delay: 0.2s; }
.typing span:nth-child(3) { animation-delay: 0.4s; }
@keyframes blink { 0%, 80%, 100% { opacity: 0.3; } 40% { opacity: 1; } }

/* Suggestions */
.chips { position: relative; z-index: 2; display: flex; flex-wrap: wrap; gap: 8px; padding: 4px 16px 0; }
.chip { background: rgba(255, 255, 255, 0.8); border: 1px solid var(--sky-100); color: var(--sky-700); padding: 8px 14px; border-radius: 999px; font-size: 0.84rem; cursor: pointer; backdrop-filter: blur(4px); transition: background 0.14s, transform 0.14s; }
.chip:hover { background: var(--sky-50); transform: translateY(-1px); }

/* Input */
.awe-input { position: relative; z-index: 2; display: flex; align-items: center; gap: 9px; padding: 14px 16px; }
.awe-input input { flex: 1; min-width: 0; border: 1px solid var(--line); background: #fff; border-radius: 999px; padding: 13px 18px; font-size: 0.95rem; outline: none; transition: border-color 0.15s, box-shadow 0.15s; }
.awe-input input:focus { border-color: var(--sky-400); box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.18); }
.awe-input button { flex-shrink: 0; width: 46px; height: 46px; border: none; border-radius: 50%; background: linear-gradient(135deg, var(--sky-500), #4f46e5); color: #fff; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: transform 0.14s, box-shadow 0.14s, filter 0.14s; box-shadow: 0 8px 18px rgba(79, 70, 229, 0.35); }
.awe-input button:hover:not(:disabled) { transform: translateY(-1px) scale(1.04); filter: brightness(1.05); }
.awe-input button:disabled { opacity: 0.5; cursor: not-allowed; box-shadow: none; }
.awe-input button svg { width: 20px; height: 20px; fill: currentColor; }

.disclaimer { position: relative; z-index: 2; margin: 0; padding: 0 18px 14px; font-size: 0.72rem; color: var(--muted); text-align: center; }

@media (max-width: 560px) {
  .awe-card { height: min(82vh, 720px); border-radius: 20px; }
  .bubble { max-width: 88%; }
}
</style>
