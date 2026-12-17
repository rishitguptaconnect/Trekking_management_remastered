<script setup>
import { Collapse } from "bootstrap";
import { onMounted, onUnmounted, ref } from "vue";
import { useRouter } from "vue-router";
import auth from "../store/auth";
import toast from "../store/toast";

const router = useRouter();
const navCollapseRef = ref(null);

const canInstall = ref(false);
const installing = ref(false);
const supportsNativeInstall =
  typeof window !== "undefined" &&
  typeof window.Navigator !== "undefined" &&
  typeof window.Navigator.prototype.install === "function";
let deferredInstallPrompt = null;

function closeMobileMenu() {
  const el = navCollapseRef.value;
  if (el && el.classList.contains("show")) {
    Collapse.getOrCreateInstance(el).hide();
  }
}

const removeAfterEach = router.afterEach(() => {
  closeMobileMenu();
});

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
  toast.success("Trekking Management installed successfully.");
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

async function handleLogout() {
  await auth.logout();
  closeMobileMenu();
  toast.info("Signed out successfully.");
  router.push("/login");
}

onMounted(() => {
  if (supportsNativeInstall) {
    canInstall.value = true;
  }
  window.addEventListener("beforeinstallprompt", onBeforeInstallPrompt);
  window.addEventListener("appinstalled", onAppInstalled);
});

onUnmounted(() => {
  removeAfterEach();
  window.removeEventListener("beforeinstallprompt", onBeforeInstallPrompt);
  window.removeEventListener("appinstalled", onAppInstalled);
});
</script>

<template>
  <header>
    <nav
      class="navbar navbar-expand-lg navbar-dark bg-dark shadow-sm"
      aria-label="Primary"
    >
      <div class="container">
        <RouterLink class="navbar-brand" to="/">
          Trekking Management
        </RouterLink>

        <button
          class="navbar-toggler"
          type="button"
          data-bs-toggle="collapse"
          data-bs-target="#mainNavbar"
          aria-controls="mainNavbar"
          aria-expanded="false"
          aria-label="Toggle navigation menu"
        >
          <span class="navbar-toggler-icon"></span>
        </button>

        <div
          id="mainNavbar"
          ref="navCollapseRef"
          class="collapse navbar-collapse"
        >
          <ul class="navbar-nav me-auto mb-2 mb-lg-0">
            <li class="nav-item">
              <RouterLink
                class="nav-link"
                exact-active-class="active"
                to="/"
              >
                Home
              </RouterLink>
            </li>

            <template v-if="auth.role === 'admin'">
              <li class="nav-item">
                <RouterLink
                  class="nav-link"
                  active-class="active"
                  to="/admin/dashboard"
                >
                  Dashboard
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink
                  class="nav-link"
                  active-class="active"
                  to="/admin/treks"
                >
                  Treks
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink
                  class="nav-link"
                  active-class="active"
                  to="/admin/staff"
                >
                  Staff
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink
                  class="nav-link"
                  active-class="active"
                  to="/admin/users"
                >
                  Trekkers
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink
                  class="nav-link"
                  active-class="active"
                  to="/admin/bookings"
                >
                  Bookings
                </RouterLink>
              </li>
            </template>

            <li v-else-if="auth.role === 'staff'" class="nav-item">
              <RouterLink
                class="nav-link"
                active-class="active"
                to="/staff/dashboard"
              >
                Assigned Treks
              </RouterLink>
            </li>

            <template v-else-if="auth.role === 'user'">
              <li class="nav-item">
                <RouterLink
                  class="nav-link"
                  active-class="active"
                  to="/user/dashboard"
                >
                  Dashboard
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink
                  class="nav-link"
                  active-class="active"
                  to="/user/treks"
                >
                  Explore Treks
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink
                  class="nav-link"
                  active-class="active"
                  to="/user/bookings"
                >
                  My Bookings
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink
                  class="nav-link"
                  active-class="active"
                  to="/user/profile"
                >
                  Profile
                </RouterLink>
              </li>
            </template>
          </ul>

          <div class="d-flex flex-wrap align-items-center gap-2 pt-2 pt-lg-0">
            <button
              v-if="canInstall"
              type="button"
              class="btn btn-outline-info btn-sm"
              :aria-disabled="installing ? 'true' : undefined"
              @click="handleInstallClick"
            >
              Install App
            </button>

            <template v-if="auth.isAuthenticated">
              <span class="text-light small me-1">
                {{ auth.user?.full_name }}
                <span class="badge bg-secondary text-uppercase ms-1">
                  {{ auth.role }}
                </span>
              </span>
              <button
                type="button"
                class="btn btn-outline-light btn-sm"
                @click="handleLogout"
              >
                Logout
              </button>
            </template>

            <template v-else>
              <RouterLink class="btn btn-outline-light btn-sm" to="/login">
                Sign In
              </RouterLink>
              <RouterLink class="btn btn-success btn-sm" to="/register">
                Trekker Sign Up
              </RouterLink>
            </template>
          </div>
        </div>
      </div>
    </nav>
  </header>
</template>
