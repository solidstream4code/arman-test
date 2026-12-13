import { createApp } from "vue";
import { createPinia } from "pinia";
import App from "./App.vue";
import router from "./router";
import "./assets/main.css";

const app = createApp(App);

// Global currency filter helper available as $money in templates.
app.config.globalProperties.$money = (v) =>
  "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

app.use(createPinia());
app.use(router);
app.mount("#app");
