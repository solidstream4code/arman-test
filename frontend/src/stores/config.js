import { defineStore } from "pinia";
import api from "@/api";

export const useConfig = defineStore("config", {
  state: () => ({
    store: null,
    loaded: false,
  }),
  actions: {
    async load() {
      if (this.loaded) return this.store;
      const { data } = await api.get("/store-config/");
      this.store = data;
      this.loaded = true;
      return data;
    },
  },
});
