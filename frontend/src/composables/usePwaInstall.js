import { ref } from "vue";
import toast from "../store/toast";

const canInstall = ref(false);
const installing = ref(false);
const supportsNativeInstall =
  typeof window !== "undefined" &&
  typeof window.Navigator !== "undefined" &&
  typeof window.Navigator.prototype.install === "function";

let deferredInstallPrompt = null;
let initialized = false;

function onBeforeInstallPrompt(event) {
  event.preventDefault();
  deferredInstallPrompt = event;
  if (!supportsNativeInstall) {
    canInstall.value = true;
  }
}

function onAppInstalled() {
  deferredInstallPrompt = null;
  canInstall.value = false;
  toast.success("SummitOps installed successfully.");
}

function initPwaInstallListeners() {
  if (initialized || typeof window === "undefined") return;
  initialized = true;
  if (supportsNativeInstall) {
    canInstall.value = true;
  }
  window.addEventListener("beforeinstallprompt", onBeforeInstallPrompt);
  window.addEventListener("appinstalled", onAppInstalled);
}

async function handleInstallClick() {
  if (installing.value) return;
  installing.value = true;
  try {
    if (supportsNativeInstall) {
      await navigator.install();
      canInstall.value = false;
      toast.success("App installed or opened.");
    } else if (deferredInstallPrompt) {
      const promptEvent = deferredInstallPrompt;
      deferredInstallPrompt = null;
      await promptEvent.prompt();
      const { outcome } = await promptEvent.userChoice;
      if (outcome === "accepted") {
        toast.success("App installation accepted.");
      }
      if (!deferredInstallPrompt) {
        canInstall.value = false;
      }
    }
  } catch (err) {
    if (err?.name !== "AbortError") {
      toast.error("Unable to start app installation.");
    }
  } finally {
    installing.value = false;
  }
}

export function usePwaInstall() {
  initPwaInstallListeners();
  return { canInstall, installing, handleInstallClick };
}
