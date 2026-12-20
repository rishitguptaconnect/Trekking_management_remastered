<script setup>
import { computed } from "vue";
import { useRoute } from "vue-router";
import PortalShell from "./components/PortalShell.vue";
import ToastContainer from "./components/ToastContainer.vue";

const route = useRoute();
const isFullBleed = computed(() =>
  ["landing", "login", "register"].includes(route.name)
);
</script>

<template>
  <main v-if="isFullBleed" class="landing-main">
    <RouterView />
  </main>
  <PortalShell v-else>
    <RouterView />
  </PortalShell>
  <ToastContainer />
</template>
