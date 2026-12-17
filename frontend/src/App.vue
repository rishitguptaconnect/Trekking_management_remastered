<script setup>
import Navbar from "./components/Navbar.vue";
import ToastContainer from "./components/ToastContainer.vue";
</script>

<template>
  <Navbar />
  <main class="container py-3 py-md-4">
    <RouterView />
  </main>
  <ToastContainer />
</template>
