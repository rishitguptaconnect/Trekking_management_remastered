<script setup>
import { nextTick, ref } from "vue";
import toastStore from "../store/toast";

const toastRefs = ref([]);

function headerClass(variant) {
  const map = {
    success: "bg-success text-white",
    danger: "bg-danger text-white",
    warning: "bg-warning text-dark",
    info: "bg-info text-dark",
  };
  return map[variant] || "bg-dark text-white";
}

function titleText(variant) {
  const map = {
    success: "Success",
    danger: "Error",
    warning: "Notice",
    info: "Update",
  };
  return map[variant] || "Notification";
}

function closeBtnWhite(variant) {
  return variant === "success" || variant === "danger";
}

async function handleManualDismiss(id, index) {
  toastStore.dismiss(id);
  await nextTick();
  const remaining = toastRefs.value.filter(Boolean);
  if (remaining.length) {
    const nextEl = remaining[Math.min(index, remaining.length - 1)];
    nextEl?.querySelector("button")?.focus();
  }
}
</script>

<template>
  <div>
    <p v-if="toastStore.announcement" class="visually-hidden">
      Application notifications
    </p>
    <div class="visually-hidden" aria-live="polite">
      {{ toastStore.announcement }}
    </div>

    <div
      role="region"
      aria-label="Notifications"
      class="toast-container position-fixed bottom-0 end-0 p-3 app-toast-stack"
    >
      <div
        v-for="(item, idx) in toastStore.items"
        :key="item.id"
        ref="toastRefs"
        class="toast show shadow border-0 mb-2"
        @mouseenter="toastStore.pause(item.id)"
        @mouseleave="toastStore.resume(item.id)"
        @focusin="toastStore.pause(item.id)"
        @focusout="toastStore.resume(item.id)"
      >
        <div class="toast-header" :class="headerClass(item.variant)">
          <strong class="me-auto">{{ titleText(item.variant) }}</strong>
          <button
            type="button"
            class="btn-close"
            :class="{ 'btn-close-white': closeBtnWhite(item.variant) }"
            aria-label="Dismiss notification"
            @click="handleManualDismiss(item.id, idx)"
          ></button>
        </div>
        <div class="toast-body bg-white text-dark rounded-bottom">
          {{ item.message }}
        </div>
      </div>
    </div>
  </div>
</template>
