import { createApp } from "vue";
import { createPinia } from "pinia";
import { createRouter, createWebHistory } from "vue-router";

import App from "./App.vue";
import WorkspaceView from "./views/WorkspaceView.vue";
import AdvancedView from "./views/AdvancedView.vue";
import EvalView from "./views/EvalView.vue";
import "./style.css";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", name: "workspace", component: WorkspaceView },
    { path: "/advanced", name: "advanced", component: AdvancedView },
    { path: "/eval", name: "eval", component: EvalView },
  ],
});

const app = createApp(App);
app.use(createPinia());
app.use(router);
app.mount("#app");
