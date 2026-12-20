<script setup>
import { Collapse } from "bootstrap";
import { onUnmounted, ref } from "vue";
import { useRouter } from "vue-router";
import { usePwaInstall } from "../composables/usePwaInstall";
import auth from "../store/auth";
import toast from "../store/toast";

const router = useRouter();
const navCollapseRef = ref(null);
const { canInstall, installing, handleInstallClick } = usePwaInstall();

function closeMobileMenu() {
  const el = navCollapseRef.value;
  if (el && el.classList.contains("show")) {
    Collapse.getOrCreateInstance(el).hide();
  }
}

const removeAfterEach = router.afterEach(() => {
  closeMobileMenu();
});

async function handleLogout() {
  await auth.logout();
  closeMobileMenu();
  toast.info("Signed out successfully.");
  router.push("/login");
}

onUnmounted(() => {
  removeAfterEach();
});
</script>

<template>
  <header class="sticky-top">
    <nav class="navbar navbar-expand-lg navbar-dark so-navbar-app" aria-label="Primary">
      <div class="container-xl px-3 px-md-4">
        <RouterLink
          class="navbar-brand d-flex align-items-center gap-2 py-0 text-decoration-none"
          to="/"
          aria-label="SummitOps"
        >
          <img
            src="/icons/icon.svg"
            alt=""
            width="34"
            height="34"
            class="rounded-2 flex-shrink-0"
          />
          <span class="d-flex flex-column">
            <span class="so-brand-wordmark" style="color: #ffffff">SummitOps</span>
            <span
              class="so-brand-sub"
              style="color: rgba(193, 236, 212, 0.85)"
            >
              Alpine Dispatch OS
            </span>
          </span>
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
          <ul class="navbar-nav mx-auto mb-2 mb-lg-0 gap-lg-1">
            <template v-if="auth.role === 'admin'">
              <li class="nav-item">
                <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/admin/dashboard">
                  Dashboard
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/admin/treks">
                  Treks
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/admin/staff">
                  Staff
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/admin/users">
                  Trekkers
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/admin/bookings">
                  Bookings
                </RouterLink>
              </li>
            </template>

            <li v-else-if="auth.role === 'staff'" class="nav-item">
              <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/staff/dashboard">
                Assigned Treks
              </RouterLink>
            </li>

            <template v-else-if="auth.role === 'user'">
              <li class="nav-item">
                <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/user/dashboard">
                  Dashboard
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/user/treks">
                  Explore Treks
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/user/bookings">
                  My Bookings
                </RouterLink>
              </li>
              <li class="nav-item">
                <RouterLink class="nav-link so-nav-link-dark" active-class="active" to="/user/profile">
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
              <span class="small me-1 fw-semibold" style="color: #f8f9ff">
                {{ auth.user?.full_name }}
                <span
                  class="badge text-uppercase ms-1"
                  style="background: #1b4332; color: #c1ecd4"
                >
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
                Start Free Pilot
              </RouterLink>
            </template>
          </div>
        </div>
      </div>
    </nav>
  </header>
</template>
