<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { usePwaInstall } from "../composables/usePwaInstall";
import api from "../services/api";
import auth, { getDashboardPath } from "../store/auth";
import toast from "../store/toast";

const router = useRouter();
const { canInstall, installing, handleInstallClick } = usePwaInstall();

const stats = ref({
  total_treks: 0,
  open_treks: 0,
  completed_treks: 0,
  total_trekkers: 0,
  upcoming_open_treks: [],
});
const loading = ref(true);
const errorMessage = ref("");

function difficultyClass(diff) {
  if (diff === "Easy") return "so-diff-easy";
  if (diff === "Moderate") return "so-diff-mod";
  if (diff === "Hard") return "so-diff-hard";
  return "so-diff-default";
}

function countByDifficulty(diff) {
  return (stats.value.upcoming_open_treks || []).filter(
    (trek) => trek.difficulty === diff
  ).length;
}

function handleManifestExport() {
  if (auth.role === "user") {
    router.push("/user/bookings");
  } else if (auth.isAuthenticated) {
    router.push(getDashboardPath(auth.role));
  } else {
    toast.info("Sign in to export your live booking history as CSV.");
    router.push("/login");
  }
}

async function fetchPublicStats() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const data = await api.get("/public/stats");
    stats.value = {
      total_treks: data.total_treks ?? 0,
      open_treks: data.open_treks ?? 0,
      completed_treks: data.completed_treks ?? 0,
      total_trekkers: data.total_trekkers ?? 0,
      upcoming_open_treks: data.upcoming_open_treks || [],
    };
  } catch (err) {
    errorMessage.value = err.message || "Unable to load live platform overview.";
  } finally {
    loading.value = false;
  }
}

onMounted(fetchPublicStats);
</script>

<template>
  <div class="so-page">
    <!-- ==================== HERO SECTION ==================== -->
    <section id="hero" class="so-hero">
      <div class="so-orb so-orb-1" aria-hidden="true"></div>
      <div class="so-orb so-orb-2" aria-hidden="true"></div>

      <!-- Blended Hero Top Actions (no navbar) -->
      <div class="so-hero-topbar">
        <button
          v-if="canInstall"
          type="button"
          class="so-hero-top-btn so-hero-top-install"
          :disabled="installing"
          :aria-disabled="installing ? 'true' : undefined"
          @click="handleInstallClick"
        >
          <span class="material-symbols-outlined so-ico-sm">download</span>
          Install App
        </button>

        <RouterLink
          v-if="!auth.isAuthenticated"
          to="/login"
          class="so-hero-top-btn so-hero-top-signin"
        >
          <span class="material-symbols-outlined so-ico-sm">login</span>
          Sign In
        </RouterLink>
        <RouterLink
          v-else
          :to="getDashboardPath(auth.role)"
          class="so-hero-top-btn so-hero-top-signin"
        >
          <span class="material-symbols-outlined so-ico-sm">dashboard</span>
          Dashboard
        </RouterLink>
      </div>

      <div class="container-xl px-3 px-md-4 position-relative">
        <div class="so-hero-header">
          <!-- Eyebrow Status Pill -->
          <div class="so-eyebrow-pill mb-3">
            <span class="so-eyebrow-ping"></span>
            <span class="material-symbols-outlined so-ico-sm so-text-primary">landscape</span>
            <span class="so-eyebrow-bold">Himalayan Trekking &amp; Expedition Management</span>
            <span class="so-eyebrow-sep">|</span>
            <span class="so-eyebrow-sub">
              <span class="material-symbols-outlined so-ico-xs so-text-primary">event_available</span>
              Live Slot Availability
            </span>
          </div>

          <!-- Headline -->
          <h1 class="so-display-title mb-3">
            Plan &amp; manage guided treks with
            <span class="so-text-secondary">live slot booking</span>,
            trail rosters &amp; seamless operations.
          </h1>

          <!-- Subtitle -->
          <p class="so-lead mb-4">
            From Kedarkantha winter summits to Valley of Flowers and Roopkund
            ascents, SummitOps brings trek discovery, conflict-free slot
            reservations, guide rosters, and automated departure updates into
            one unified platform.
          </p>

          <!-- Regional Departures Banner -->
          <div class="w-100 pt-2 pb-4 pb-lg-5">
            <p class="so-trust-caption mb-3">
              Curated Guided Departures Across India's Iconic Himalayan Regions
            </p>
            <div class="so-trust-logos">
              <span class="so-trust-item">
                <span class="material-symbols-outlined so-text-secondary">terrain</span>
                Garhwal Himalayas
              </span>
              <span class="so-trust-item">
                <span class="material-symbols-outlined so-text-primary-mid">hiking</span>
                Kullu &amp; Spiti
              </span>
              <span class="so-trust-item">
                <span class="material-symbols-outlined so-text-secondary">explore</span>
                Uttarakhand Valleys
              </span>
              <span class="so-trust-item">
                <span class="material-symbols-outlined so-text-primary">landscape</span>
                Alpine Ridge Trails
              </span>
              <span class="so-trust-item">
                <span class="material-symbols-outlined so-text-secondary">ac_unit</span>
                Seasonal Winter Summits
              </span>
            </div>
          </div>
        </div>

        <!-- ==================== HERO OPERATIONS CONSOLE MOCKUP ==================== -->
        <div id="overview" class="so-console mx-auto text-start">
          <!-- Console Header -->
          <div class="so-console-bar">
            <div class="d-flex align-items-center gap-3 flex-wrap">
              <div class="d-flex align-items-center gap-1">
                <span class="so-win-dot so-dot-red"></span>
                <span class="so-win-dot so-dot-orange"></span>
                <span class="so-win-dot so-dot-mint"></span>
              </div>
              <span class="so-console-divider"></span>
              <span class="d-inline-flex align-items-center gap-2 so-console-title">
                <span class="material-symbols-outlined so-ico-sm" style="color: #ffdbcd">terrain</span>
                TREK OPERATIONS CONSOLE: HIMALAYAN SEASON
              </span>
            </div>

            <div class="so-console-meta">
              <span aria-hidden="true">&nbsp;</span>
              <span aria-hidden="true">&nbsp;</span>
              <span aria-hidden="true">&nbsp;</span>
              <span class="so-console-clock">IST (UTC+05:30)</span>
            </div>
          </div>

          <!-- Console Grid -->
          <div class="so-console-body">
            <div class="row g-4 align-items-stretch">
              <!-- Left Column (8 cols) -->
              <div class="col-lg-8 d-flex flex-column gap-3">
                <!-- Seasonal Trek Capacity & Booking Pace -->
                <div class="so-panel">
                  <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
                    <div class="d-flex align-items-center gap-2">
                      <span class="material-symbols-outlined so-text-primary so-ico-md">elevation</span>
                      <span class="so-panel-title">Seasonal Trek Capacity &amp; Booking Pace</span>
                    </div>
                    <div class="d-flex flex-wrap align-items-center gap-2">
                      <span class="so-chip-blue">Active Season: 2026–27</span>
                      <span class="so-chip-orange">
                        <span class="material-symbols-outlined so-ico-xs">lock</span>
                        Atomic Slot Locking
                      </span>
                    </div>
                  </div>

                  <div class="so-elev-box">
                    <div class="so-elev-labels">
                      <span>Kedarkantha</span>
                      <span>Hampta Pass</span>
                      <span class="so-text-secondary fw-bold">Valley of Flowers</span>
                      <span>Roopkund</span>
                      <span>Goechala</span>
                    </div>

                    <div class="so-elev-chart">
                      <svg viewBox="0 0 800 120" preserveAspectRatio="none" class="w-100 h-100">
                        <defs>
                          <linearGradient id="soElevationGrad" x1="0" x2="0" y1="0" y2="1">
                            <stop offset="0%" stop-color="#1b4332" stop-opacity="0.35" />
                            <stop offset="100%" stop-color="#1b4332" stop-opacity="0.0" />
                          </linearGradient>
                        </defs>
                        <path
                          d="M 0,110 Q 150,105 200,85 T 400,68 T 600,35 L 750,10 L 800,8 L 800,120 L 0,120 Z"
                          fill="url(#soElevationGrad)"
                        />
                        <path
                          d="M 0,110 Q 150,105 200,85 T 400,68 T 600,35 L 750,10 L 800,8"
                          fill="none"
                          stroke="#012d1d"
                          stroke-width="3"
                          stroke-linecap="round"
                        />
                        <circle cx="50" cy="108" r="4" fill="#012d1d" />
                        <circle cx="200" cy="85" r="4" fill="#012d1d" />
                        <circle cx="400" cy="68" r="9" fill="#a33e00" opacity="0.28" class="so-svg-pulse" />
                        <circle cx="400" cy="68" r="5" fill="#a33e00" />
                        <circle cx="600" cy="35" r="4" fill="#717973" />
                        <circle cx="750" cy="10" r="4" fill="#717973" />
                      </svg>
                      <div class="so-elev-tooltip">
                        <span class="so-tooltip-dot"></span>
                        <span>Kedarkantha Winter Summit | 18 Slots Open | Easy</span>
                      </div>
                    </div>

                    <div class="row g-2 mt-2 text-center">
                      <div class="col-6 col-sm-3">
                        <div class="so-mini-stat">
                          <div class="so-mini-label">Total Treks</div>
                          <div class="so-mini-val">{{ loading ? "—" : stats.total_treks }}</div>
                        </div>
                      </div>
                      <div class="col-6 col-sm-3">
                        <div class="so-mini-stat">
                          <div class="so-mini-label">Open Treks</div>
                          <div class="so-mini-val">{{ loading ? "—" : stats.open_treks }}</div>
                        </div>
                      </div>
                      <div class="col-6 col-sm-3">
                        <div class="so-mini-stat">
                          <div class="so-mini-label">Active Trekkers</div>
                          <div class="so-mini-val">{{ loading ? "—" : stats.total_trekkers }}</div>
                        </div>
                      </div>
                      <div class="col-6 col-sm-3">
                        <div class="so-mini-stat">
                          <div class="so-mini-label">Completed Treks</div>
                          <div class="so-mini-val so-text-secondary">{{ loading ? "—" : stats.completed_treks }}</div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Live Departure Schedule & Trail Mix -->
                <div class="so-panel flex-grow-1 d-flex flex-column">
                  <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
                    <span class="so-panel-subhead">
                      <span class="material-symbols-outlined so-ico-sm so-text-primary">route</span>
                      Live Departure Schedule &amp; Trail Mix
                    </span>
                    <span class="so-muted-mono">PostgreSQL Row-Locked Slot Control</span>
                  </div>
                  <div class="so-trail-mix">
                    <div class="row g-2 mb-3">
                      <div class="col-4">
                        <div class="so-mix-row">
                          <span class="so-mix-label">Easy Trails</span>
                          <span class="so-diff-badge so-diff-easy">{{ loading ? "—" : countByDifficulty("Easy") }} Open</span>
                        </div>
                      </div>
                      <div class="col-4">
                        <div class="so-mix-row">
                          <span class="so-mix-label">Moderate</span>
                          <span class="so-diff-badge so-diff-mod">{{ loading ? "—" : countByDifficulty("Moderate") }} Open</span>
                        </div>
                      </div>
                      <div class="col-4">
                        <div class="so-mix-row">
                          <span class="so-mix-label">Hard Ascents</span>
                          <span class="so-diff-badge so-diff-hard">{{ loading ? "—" : countByDifficulty("Hard") }} Open</span>
                        </div>
                      </div>
                    </div>

                    <div class="so-lifecycle-strip mb-3">
                      <span class="so-lifecycle-label">Trek Lifecycle</span>
                      <div class="d-flex flex-wrap align-items-center gap-2">
                        <span class="so-life-pill so-life-open">Open</span>
                        <span class="so-life-arrow" aria-hidden="true">&rarr;</span>
                        <span class="so-life-pill so-life-ongoing">Ongoing</span>
                        <span class="so-life-arrow" aria-hidden="true">&rarr;</span>
                        <span class="so-life-pill so-life-done">Completed</span>
                      </div>
                    </div>

                    <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mt-auto">
                      <span class="so-trail-lock-badge">
                        <span class="so-status-dot-dark"></span>
                        PostgreSQL Row-Locked Slot Control
                      </span>
                      <span class="so-trail-meta">
                        Cancel &amp; Re-Book Ready &bull; Live Capacity Sync
                      </span>
                    </div>
                  </div>
                </div>
              </div>

              <!-- Right Column (4 cols) -->
              <div class="col-lg-4 d-flex flex-column gap-3">
                <!-- Trek Participant Roster -->
                <div class="so-panel">
                  <div class="d-flex align-items-center justify-content-between gap-2 mb-3">
                    <span class="so-panel-title d-inline-flex align-items-center gap-1">
                      <span class="material-symbols-outlined so-ico-sm so-text-primary">groups</span>
                      Trek Participant Roster
                    </span>
                    <span class="so-chip-mint">Live Bookings</span>
                  </div>

                  <div class="d-flex flex-column gap-2">
                    <div class="so-vital-row">
                      <div class="d-flex align-items-center gap-2">
                        <span class="so-avatar so-avatar-primary">AS</span>
                        <div>
                          <div class="so-vital-name">Aarav Sharma (Trek Leader)</div>
                          <div class="so-vital-sub">Assigned Staff | Kedarkantha &bull; 4 Days</div>
                        </div>
                      </div>
                      <span class="so-vital-pill so-pill-mint">Lead Guide</span>
                    </div>

                    <div class="so-vital-row">
                      <div class="d-flex align-items-center gap-2">
                        <span class="so-avatar so-avatar-soft">MN</span>
                        <div>
                          <div class="so-vital-name">Meera Nair</div>
                          <div class="so-vital-sub">Booking Confirmed &bull; Slot #04</div>
                        </div>
                      </div>
                      <span class="so-vital-pill so-pill-mint">Booked</span>
                    </div>

                    <div class="so-vital-row so-vital-row-warn">
                      <div class="d-flex align-items-center gap-2">
                        <span class="so-avatar so-avatar-orange">RD</span>
                        <div>
                          <div class="so-vital-name">Rohan Deshmukh</div>
                          <div class="so-vital-sub" style="color: #7c2e00">Cancelled &bull; Slot Auto-Restored</div>
                        </div>
                      </div>
                      <span class="so-vital-pill so-pill-orange">Re-bookable</span>
                    </div>
                  </div>

                  <div class="so-roster-note mt-3">
                    <span class="material-symbols-outlined so-ico-sm so-text-secondary flex-shrink-0">info</span>
                    <span>
                      Automated Dispatch: Daily pre-trek reminder emails and
                      monthly admin activity reports run automatically on
                      schedule.
                    </span>
                  </div>
                </div>

                <!-- Operations & Automation -->
                <div class="so-panel flex-grow-1 d-flex flex-column justify-content-between">
                  <div>
                    <div class="d-flex align-items-center justify-content-between gap-2 mb-2">
                      <span class="so-panel-title d-inline-flex align-items-center gap-1">
                        <span class="material-symbols-outlined so-ico-sm so-text-secondary">settings_suggest</span>
                        Operations &amp; Automation
                      </span>
                      <span class="so-status-dot-dark"></span>
                    </div>
                    <p class="so-ops-desc mb-3">
                      End-to-end booking integrity, scheduled notifications, and
                      exportable participant records.
                    </p>
                    <div class="d-flex flex-column gap-2">
                      <div class="so-ops-row">
                        <span>Slot Concurrency:</span>
                        <strong>Row-Locked Atomic Booking</strong>
                      </div>
                      <div class="so-ops-row">
                        <span>Trekker Reminders:</span>
                        <strong>Automated Daily Email Digest</strong>
                      </div>
                      <div class="so-ops-row">
                        <span>Admin Reporting:</span>
                        <strong>Scheduled Monthly Summary</strong>
                      </div>
                    </div>
                  </div>
                  <button
                    type="button"
                    class="so-btn-soft w-100 mt-3"
                    @click="handleManifestExport"
                  >
                    <span class="material-symbols-outlined so-ico-sm">download</span>
                    Export Booking History (CSV)
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== CORE CAPABILITIES PILLAR GRID ==================== -->
    <section id="features" class="so-section so-bg-low">
      <div class="container-xl px-3 px-md-4">
        <div class="d-flex flex-column flex-md-row align-items-md-end justify-content-between gap-3 mb-5">
          <div>
            <span class="so-eyebrow">Built for Trekkers &amp; Expedition Teams</span>
            <h2 class="so-section-title mt-1 mb-0">
              Everything from trail discovery to summit wrap-up.
            </h2>
          </div>
          <p class="so-section-side mb-0">
            One platform uniting trekkers, assigned trek leaders, and operations
            admins—eliminating manual spreadsheets, double bookings, and missed
            updates.
          </p>
        </div>

        <div class="row g-4">
          <div class="col-md-6 col-lg-3">
            <div class="so-pillar-card h-100">
              <div class="so-pillar-body">
                <div class="so-pillar-icon so-text-primary">
                  <span class="material-symbols-outlined">explore</span>
                </div>
                <h3 class="so-pillar-title">Live Trek Catalog &amp; Atomic Booking</h3>
                <p class="so-pillar-text">
                  Browse open Himalayan departures by region, difficulty, and
                  dates. Reserve slots instantly with database-level row locking
                  that prevents overbooking, plus flexible cancellation and
                  re-booking.
                </p>
              </div>
              <div class="so-pillar-foot">
                <span class="material-symbols-outlined so-ico-sm so-text-secondary">check_circle</span>
                Zero Overbooking Guarantee
              </div>
            </div>
          </div>

          <div class="col-md-6 col-lg-3">
            <div class="so-pillar-card h-100">
              <div class="so-pillar-body">
                <div class="so-pillar-icon so-text-primary">
                  <span class="material-symbols-outlined">groups</span>
                </div>
                <h3 class="so-pillar-title">Trek Leader &amp; Roster Management</h3>
                <p class="so-pillar-text">
                  Assign dedicated staff leaders to every trek. Leaders can
                  monitor live participant lists, adjust slot capacity safely,
                  handle cancellations, and update trek status from Open to
                  Ongoing and Completed.
                </p>
              </div>
              <div class="so-pillar-foot">
                <span class="material-symbols-outlined so-ico-sm so-text-secondary">check_circle</span>
                Dedicated Staff Workspace
              </div>
            </div>
          </div>

          <div class="col-md-6 col-lg-3">
            <div class="so-pillar-card h-100">
              <div class="so-pillar-body">
                <div class="so-pillar-icon so-text-primary">
                  <span class="material-symbols-outlined">analytics</span>
                </div>
                <h3 class="so-pillar-title">Operations Analytics &amp; Governance</h3>
                <p class="so-pillar-text">
                  Give administrators a real-time view of trek utilization,
                  booking trends, staff assignments, and user accounts—with
                  instant access control and role-based permissions.
                </p>
              </div>
              <div class="so-pillar-foot">
                <span class="material-symbols-outlined so-ico-sm so-text-secondary">check_circle</span>
                Role-Based Access Control
              </div>
            </div>
          </div>

          <div class="col-md-6 col-lg-3">
            <div class="so-pillar-card h-100">
              <div class="so-pillar-body">
                <div class="so-pillar-icon so-text-secondary">
                  <span class="material-symbols-outlined">schedule_send</span>
                </div>
                <h3 class="so-pillar-title">Automated Reminders &amp; CSV Exports</h3>
                <p class="so-pillar-text">
                  Keep every trekker prepared with scheduled pre-trek email
                  reminders, compile automated monthly performance reports for
                  admins, and export booking histories to CSV on demand.
                </p>
              </div>
              <div class="so-pillar-foot so-text-secondary">
                <span class="material-symbols-outlined so-ico-sm">check_circle</span>
                Scheduled Background Jobs
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== LIVE UPCOMING OPEN TREKS ==================== -->
    <section id="treks" class="so-section so-bg-surface">
      <div class="container-xl px-3 px-md-4">
        <div class="d-flex flex-column flex-md-row align-items-md-end justify-content-between gap-3 mb-4">
          <div>
            <span class="so-eyebrow">Live From Trek Catalog</span>
            <h2 class="so-section-title mt-1 mb-0">
              Upcoming Open Treks
            </h2>
          </div>
          <div class="d-flex flex-wrap align-items-center gap-2">
            <span class="so-chip-blue">{{ stats.total_treks }} Total Treks</span>
            <span class="so-chip-mint">{{ stats.open_treks }} Open</span>
            <span class="so-chip-blue">{{ stats.total_trekkers }} Trekkers</span>
            <RouterLink
              v-if="!auth.isAuthenticated"
              to="/register"
              class="so-link-action ms-md-2"
            >
              Register to book &rarr;
            </RouterLink>
            <RouterLink
              v-else-if="auth.role === 'user'"
              to="/user/treks"
              class="so-link-action ms-md-2"
            >
              Filter all treks &rarr;
            </RouterLink>
          </div>
        </div>

        <div v-if="errorMessage" class="alert alert-warning py-2 mb-4" role="alert">
          {{ errorMessage }}
        </div>

        <div v-if="loading" class="so-empty-state">
          <span class="material-symbols-outlined so-text-primary mb-2" style="font-size: 2rem">sync</span>
          <p class="mb-0">Loading live expedition catalog...</p>
        </div>

        <div v-else-if="!stats.upcoming_open_treks.length" class="so-empty-state">
          <span class="material-symbols-outlined so-text-primary mb-2" style="font-size: 2rem">terrain</span>
          <p class="fw-semibold mb-1" style="color: #012d1d">
            No open upcoming treks are listed right now.
          </p>
          <p class="small mb-0">
            Create a trekker account or sign in as Admin to publish new expeditions.
          </p>
        </div>

        <div v-else class="row g-4">
          <div
            v-for="trek in stats.upcoming_open_treks"
            :key="trek.id"
            class="col-md-6 col-xl-3"
          >
            <div class="so-trek-card h-100">
              <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
                <h3 class="so-trek-name mb-0">{{ trek.name }}</h3>
                <span class="so-vital-pill so-pill-mint">{{ trek.status }}</span>
              </div>
              <div class="so-trek-meta mb-2">
                {{ trek.location }} &bull; {{ trek.duration_days }} day(s)
              </div>
              <div class="d-flex flex-wrap gap-1 mb-2">
                <span class="so-diff-badge" :class="difficultyClass(trek.difficulty)">
                  {{ trek.difficulty }}
                </span>
                <span class="so-slot-badge">
                  {{ trek.available_slots }} / {{ trek.total_slots }} slots open
                </span>
              </div>
              <div class="so-trek-dates mb-2">
                <strong>Dates:</strong> {{ trek.start_date }} &rarr; {{ trek.end_date }}
              </div>
              <p class="so-trek-desc flex-grow-1 mb-3">{{ trek.description }}</p>
              <div class="pt-3 so-trek-foot">
                <RouterLink
                  v-if="!auth.isAuthenticated"
                  to="/login"
                  class="so-btn-soft w-100"
                >
                  Sign In to Book
                </RouterLink>
                <RouterLink
                  v-else-if="auth.role === 'user'"
                  to="/user/treks"
                  class="so-btn-primary w-100"
                >
                  Book Now
                </RouterLink>
                <RouterLink
                  v-else
                  :to="getDashboardPath(auth.role)"
                  class="so-btn-soft w-100"
                >
                  Open Dashboard
                </RouterLink>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== OPERATIONAL NUMBERS & PROOF ==================== -->
    <section id="metrics" class="so-metrics-band">
      <div class="container-xl px-3 px-md-4">
        <div class="row g-4 text-center">
          <div class="col-6 col-lg-3 so-metric-col">
            <div class="so-metric-num text-white">100%</div>
            <div class="so-metric-label">Atomic Slot Accuracy</div>
            <div class="so-metric-sub">Zero overbookings via row-level locking</div>
          </div>
          <div class="col-6 col-lg-3 so-metric-col">
            <div class="so-metric-num" style="color: #fd6c1a">3</div>
            <div class="so-metric-label">Role-Based Portals</div>
            <div class="so-metric-sub">Dedicated Trekker, Staff &amp; Admin views</div>
          </div>
          <div class="col-6 col-lg-3 so-metric-col">
            <div class="so-metric-num text-white">24/7</div>
            <div class="so-metric-label">Self-Service Booking</div>
            <div class="so-metric-sub">Instant reservations, cancellations &amp; re-booking</div>
          </div>
          <div class="col-6 col-lg-3 so-metric-col">
            <div class="so-metric-num" style="color: #ffdbcd">1-Click</div>
            <div class="so-metric-label">CSV &amp; Report Exports</div>
            <div class="so-metric-sub">Automated reminders &amp; monthly summaries</div>
          </div>
        </div>

        <div class="so-live-db-strip mt-4 pt-3 text-center">
          <span>Live Platform Snapshot: </span>
          <strong>{{ stats.total_treks }}</strong> Treks &bull;
          <strong>{{ stats.open_treks }}</strong> Open &bull;
          <strong>{{ stats.completed_treks }}</strong> Completed &bull;
          <strong>{{ stats.total_trekkers }}</strong> Registered Trekkers
        </div>
      </div>
    </section>

    <!-- ==================== TESTIMONIAL / CASE STUDY ==================== -->
    <section id="testimonial" class="so-section so-bg-low">
      <div class="container-xl px-3 px-md-4">
        <div class="so-testimonial-card mx-auto">
          <div class="row g-0">
            <div class="col-lg-5 so-testimonial-media">
              <svg
                viewBox="0 0 420 360"
                class="so-crest-svg"
                preserveAspectRatio="xMidYMid slice"
                aria-hidden="true"
              >
                <defs>
                  <linearGradient id="soCrestSky" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stop-color="#012d1d" />
                    <stop offset="55%" stop-color="#1b4332" />
                    <stop offset="100%" stop-color="#012d1d" />
                  </linearGradient>
                  <linearGradient id="soCrestGlow" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#fd6c1a" stop-opacity="0.32" />
                    <stop offset="100%" stop-color="#fd6c1a" stop-opacity="0" />
                  </linearGradient>
                </defs>
                <rect width="420" height="360" fill="url(#soCrestSky)" />
                <circle cx="315" cy="88" r="76" fill="url(#soCrestGlow)" />
                <circle cx="315" cy="88" r="24" fill="#fd6c1a" fill-opacity="0.88" />
                <path
                  d="M0 285 L92 162 L162 248 L244 128 L334 238 L420 175 L420 360 L0 360 Z"
                  fill="#0b3b29"
                />
                <path
                  d="M0 308 L78 214 L148 278 L228 168 L312 268 L420 205 L420 360 L0 360 Z"
                  fill="#012d1d"
                />
                <path
                  d="M228 168 L206 198 L222 192 L228 202 L238 190 L252 197 Z"
                  fill="#c1ecd4"
                  fill-opacity="0.9"
                />
                <path
                  d="M92 162 L76 184 L89 180 L95 188 L103 178 L112 184 Z"
                  fill="#c1ecd4"
                  fill-opacity="0.55"
                />
                <path
                  d="M35 322 Q130 280 218 292 T405 268"
                  fill="none"
                  stroke="#c1ecd4"
                  stroke-opacity="0.28"
                  stroke-width="2"
                  stroke-dasharray="5 7"
                />
              </svg>
              <div class="so-media-crest-badge" aria-hidden="true">
                <svg viewBox="0 0 64 64" width="44" height="44">
                  <circle cx="32" cy="32" r="29" fill="none" stroke="#c1ecd4" stroke-opacity="0.6" stroke-width="2" />
                  <path d="M13 44 L28 21 L37 35 L43 26 L51 44 Z" fill="#c1ecd4" />
                  <circle cx="44" cy="18" r="4" fill="#fd6c1a" />
                </svg>
              </div>
              <span class="so-media-badge">HIMALAYAN TREK OPERATIONS</span>
            </div>
            <div class="col-lg-7 p-4 p-md-5 d-flex flex-column justify-content-between">
              <div>
                <div class="d-flex align-items-center gap-1 mb-3 so-text-secondary">
                  <span
                    v-for="n in 5"
                    :key="n"
                    class="material-symbols-outlined so-ico-md"
                    style="font-variation-settings: 'FILL' 1"
                  >
                    star
                  </span>
                  <span class="so-verified-tag ms-2">Verified Trek Leader Story</span>
                </div>
                <blockquote class="so-quote mb-4">
                  “Moving our seasonal departures onto SummitOps replaced
                  scattered spreadsheets and WhatsApp slot tracking. Trekkers
                  see exact remaining seats before booking, our leaders get
                  clean participant rosters in seconds, and automated pre-trek
                  reminders cut last-minute confusion completely.”
                </blockquote>
              </div>

              <div>
                <div class="d-flex align-items-center gap-3">
                  <span class="so-avatar-lg">VN</span>
                  <div>
                    <div class="fw-bold" style="color: #012d1d">Vikram Negi</div>
                    <div class="small" style="color: #414844">
                      Senior Trek Leader &amp; Trail Operations Coordinator
                    </div>
                    <div class="so-cred-tag">
                      Uttarakhand &amp; Himachal Seasonal Departures
                    </div>
                  </div>
                </div>

                <div class="so-impact-strip mt-4">
                  <span><strong>Operational Impact:</strong> Zero double-bookings across peak winter and monsoon seasons</span>
                  <span>Instant participant CSV exports and automated departure reminders</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== ROLE PORTALS OVERVIEW ==================== -->
    <section id="roles" class="so-section so-bg-surface">
      <div class="container-xl px-3 px-md-4">
        <div class="text-center mx-auto mb-5" style="max-width: 720px">
          <span class="so-eyebrow">Built for Every Role in the Organisation</span>
          <h2 class="so-section-title mt-2 mb-3">
            Three dedicated portals, one unified workflow.
          </h2>
          <p class="so-section-side mx-auto mb-0">
            Whether you are reserving your next Himalayan trail, leading a group
            on the mountain, or managing seasonal operations, every role gets
            purpose-built tools.
          </p>
        </div>

        <div class="row g-4 align-items-stretch">
          <!-- Role 1: Trekkers -->
          <div class="col-md-4">
            <div class="so-price-card h-100">
              <div>
                <div class="d-flex align-items-center justify-content-between gap-2 mb-1">
                  <h3 class="so-price-title mb-0">For Trekkers</h3>
                  <span class="so-role-subbadge">Free Account</span>
                </div>
                <p class="so-price-sub mb-4">For solo hikers &amp; group adventurers</p>
                <ul class="so-price-list">
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>Browse open treks by difficulty &amp; dates</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>Reserve available slots with instant confirmation</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>View booking history, cancel, or re-book anytime</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>Receive automated pre-trek reminder emails</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>Export personal booking records as CSV</span>
                  </li>
                </ul>
              </div>
              <RouterLink to="/register" class="so-btn-soft w-100 mt-4">
                Create Trekker Account
              </RouterLink>
            </div>
          </div>

          <!-- Role 2 Featured: Trek Leaders & Staff -->
          <div class="col-md-4">
            <div class="so-price-card so-price-featured h-100">
              <span class="so-popular-badge">Trail Operations</span>
              <div>
                <div class="d-flex align-items-center justify-content-between gap-2 mb-1">
                  <h3 class="so-price-title mb-0">For Trek Leaders &amp; Staff</h3>
                  <span class="so-role-subbadge so-role-subbadge-accent">Field Workspace</span>
                </div>
                <p class="so-price-sub mb-4">For assigned guides &amp; field coordinators</p>
                <ul class="so-price-list">
                  <li class="fw-semibold">
                    <span class="material-symbols-outlined so-ico-sm so-text-secondary">check_circle</span>
                    <span>View all assigned upcoming and active treks</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-secondary">check_circle</span>
                    <span>Inspect live participant rosters &amp; booking status</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-secondary">check_circle</span>
                    <span>Safely update available slot capacity</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-secondary">check_circle</span>
                    <span>Manage participant cancellations cleanly</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-secondary">check_circle</span>
                    <span>Advance trek lifecycle (Open &rarr; Ongoing &rarr; Completed)</span>
                  </li>
                </ul>
              </div>
              <RouterLink to="/login" class="so-btn-primary w-100 mt-4 py-2">
                Staff Portal Sign In
              </RouterLink>
            </div>
          </div>

          <!-- Role 3: Operations Admins -->
          <div class="col-md-4">
            <div class="so-price-card h-100">
              <div>
                <div class="d-flex align-items-center justify-content-between gap-2 mb-1">
                  <h3 class="so-price-title mb-0">For Operations Admins</h3>
                  <span class="so-role-subbadge">Full Control</span>
                </div>
                <p class="so-price-sub mb-4">For organisation leads &amp; coordinators</p>
                <ul class="so-price-list">
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>Create, edit, and schedule seasonal treks</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>Assign trek leaders and manage staff accounts</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>Track booking trends &amp; slot utilization analytics</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>Manage trekker accounts &amp; access governance</span>
                  </li>
                  <li>
                    <span class="material-symbols-outlined so-ico-sm so-text-primary">check</span>
                    <span>Receive automated monthly activity reports</span>
                  </li>
                </ul>
              </div>
              <RouterLink to="/login" class="so-btn-soft w-100 mt-4">
                Admin Portal Sign In
              </RouterLink>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== HIGH-IMPACT CLOSING CTA ==================== -->
    <section id="get-started" class="so-section so-bg-surface pt-0">
      <div class="container-xl px-3 px-md-4">
        <div class="so-cta-banner mx-auto">
          <div class="so-cta-glow" aria-hidden="true"></div>
          <div class="position-relative" style="max-width: 720px; z-index: 1">
            <span class="so-cta-badge mb-3">
              <span class="material-symbols-outlined so-ico-xs">hiking</span>
              Ready for the Trail
            </span>
            <h2 class="so-cta-title mb-3">
              Plan your next Himalayan trek with confidence.
            </h2>
            <p class="so-cta-text mb-4">
              Create a trekker account in seconds to explore open departures,
              lock in your slot with live availability, and keep every booking
              organized in one place.
            </p>

            <div class="d-flex flex-wrap gap-3 mb-4">
              <RouterLink
                to="/register"
                class="so-btn-secondary px-4 py-3 text-decoration-none"
              >
                <span>Create Trekker Account</span>
                <span class="material-symbols-outlined so-ico-sm">arrow_forward</span>
              </RouterLink>
              <RouterLink
                to="/login"
                class="so-cta-ghost px-4 py-3 text-decoration-none"
              >
                Sign In to Portal
              </RouterLink>
            </div>

            <div class="so-cta-assurances">
              <span>
                <span class="material-symbols-outlined so-ico-sm" style="color: #ffdbcd">check_circle</span>
                Instant slot confirmation
              </span>
              <span>
                <span class="material-symbols-outlined so-ico-sm" style="color: #ffdbcd">check_circle</span>
                Automated pre-trek reminders
              </span>
              <span>
                <span class="material-symbols-outlined so-ico-sm" style="color: #ffdbcd">check_circle</span>
                Flexible cancellation &amp; re-booking
              </span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== FOOTER ==================== -->
    <footer class="so-footer">
      <div class="container-xl px-3 px-md-4">
        <div class="row g-4 pb-5">
          <div class="col-lg-4">
            <div class="d-flex align-items-center gap-2 mb-3">
              <img
                src="/icons/icon.svg"
                alt=""
                width="32"
                height="32"
                class="rounded-2"
              />
              <span class="so-footer-brand">SummitOps</span>
            </div>
            <p class="so-footer-desc mb-3">
              End-to-end trekking management and guided Himalayan expedition
              booking—built with live slot control, staff roster coordination,
              and automated reporting.
            </p>
            <div class="d-flex flex-wrap gap-2">
              <span class="so-cert-badge">
                <span class="material-symbols-outlined so-ico-xs so-text-primary">lock</span>
                Atomic Slot Locking
              </span>
              <span class="so-cert-badge">
                <span class="material-symbols-outlined so-ico-xs so-text-secondary">groups</span>
                Role-Based Portals
              </span>
              <span class="so-cert-badge">
                <span class="material-symbols-outlined so-ico-xs so-text-primary">install_mobile</span>
                Installable PWA
              </span>
              <span class="so-cert-badge">
                <span class="material-symbols-outlined so-ico-xs">schedule_send</span>
                Automated Reminders
              </span>
            </div>
          </div>

          <div class="col-6 col-md-3 col-lg-2">
            <div class="so-footer-heading">Platform</div>
            <a href="#overview" class="so-footer-link">Operations Preview</a>
            <a href="#features" class="so-footer-link">Core Features</a>
            <a href="#treks" class="so-footer-link">Upcoming Treks</a>
            <a href="#roles" class="so-footer-link">Role Portals</a>
          </div>

          <div class="col-6 col-md-3 col-lg-2">
            <div class="so-footer-heading">Regions</div>
            <a href="#treks" class="so-footer-link">Garhwal Himalayas</a>
            <a href="#treks" class="so-footer-link">Himachal Trails</a>
            <a href="#treks" class="so-footer-link">Alpine Meadows</a>
            <a href="#treks" class="so-footer-link">Winter Summits</a>
          </div>

          <div class="col-6 col-md-3 col-lg-2">
            <div class="so-footer-heading">Portals</div>
            <RouterLink to="/register" class="so-footer-link">Create Trekker Account</RouterLink>
            <RouterLink to="/login" class="so-footer-link">Trekker &amp; Staff Sign In</RouterLink>
            <a href="#treks" class="so-footer-link">Browse Open Treks</a>
          </div>

          <div class="col-6 col-md-3 col-lg-2">
            <div class="so-footer-heading">Operations Base</div>
            <div class="so-footer-hq mb-2">
              <span class="material-symbols-outlined so-ico-sm so-text-primary mt-1">location_on</span>
              <span>
                Basecamp Operations Desk<br />
                Dehradun &amp; Rishikesh Trail Hub,<br />
                Uttarakhand, India
              </span>
            </div>
            <div class="so-footer-hq">
              <span class="material-symbols-outlined so-ico-sm so-text-secondary">schedule</span>
              <span>Seasonal Support: 08:00 – 20:00 IST</span>
            </div>
          </div>
        </div>

        <div class="so-footer-bottom">
          <p class="mb-0">
            &copy; 2026 SummitOps. All rights reserved.
          </p>
          <div class="d-flex flex-wrap gap-3">
            <a href="#features" class="so-footer-link mb-0">Trek Guidelines</a>
            <a href="#roles" class="so-footer-link mb-0">Booking Policy</a>
            <a href="#get-started" class="so-footer-link mb-0">Privacy</a>
          </div>
        </div>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.so-page {
  background: var(--so-surface);
  color: var(--so-on-surface);
  font-family: var(--so-font-body);
  overflow-x: clip;
}

.so-text-primary {
  color: var(--so-primary);
}
.so-text-primary-mid {
  color: var(--so-primary-container);
}
.so-text-secondary {
  color: var(--so-secondary);
}
.so-bg-surface {
  background: var(--so-surface);
}
.so-bg-low {
  background: var(--so-surface-low);
}

.so-ico-xs {
  font-size: 0.9rem;
}
.so-ico-sm {
  font-size: 1.05rem;
}
.so-ico-md {
  font-size: 1.2rem;
}

/* Hero */
.so-hero {
  position: relative;
  padding: 4.75rem 0 4.5rem;
  overflow: hidden;
}

.so-hero-topbar {
  position: absolute;
  top: 1.5rem;
  right: 2rem;
  z-index: 5;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.6rem;
  background: transparent;
}

.so-hero-header {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  margin: 0 auto;
}

@media (max-width: 767.98px) {
  .so-hero {
    padding: 1.25rem 0 3.5rem;
  }

  .so-hero-topbar {
    position: relative;
    top: auto;
    right: auto;
    padding: 0 1rem;
    margin-bottom: 1.5rem;
  }
}

.so-hero-top-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.48rem 1rem;
  border-radius: 999px;
  font-size: 0.82rem;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
  transition: all 0.16s ease;
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
}

.so-hero-top-install {
  background: rgba(220, 233, 255, 0.55);
  border: 1px solid rgba(1, 45, 29, 0.14);
  color: var(--so-primary);
}

.so-hero-top-install:hover {
  background: rgba(220, 233, 255, 0.9);
  color: var(--so-primary);
}

.so-hero-top-signin {
  background: rgba(1, 45, 29, 0.92);
  border: 1px solid rgba(1, 45, 29, 0.2);
  color: #f8f9ff;
}

.so-hero-top-signin:hover {
  background: var(--so-primary-container);
  color: var(--so-primary-fixed);
}

.so-orb {
  position: absolute;
  border-radius: 999px;
  filter: blur(70px);
  pointer-events: none;
}

.so-orb-1 {
  top: -120px;
  right: -40px;
  width: 520px;
  height: 520px;
  background: rgba(1, 45, 29, 0.08);
}

.so-orb-2 {
  top: 40%;
  left: -140px;
  width: 380px;
  height: 380px;
  background: rgba(163, 62, 0, 0.07);
}

.so-eyebrow-pill {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  padding: 0.4rem 0.95rem;
  border-radius: 999px;
  background: var(--so-surface-high);
  box-shadow: 0 1px 4px rgba(11, 28, 48, 0.06);
  font-size: 0.72rem;
}

.so-eyebrow-ping {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 999px;
  background: var(--so-secondary-container);
  animation: so-pulse 1.6s ease-in-out infinite;
}

.so-eyebrow-bold {
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--so-on-surface);
}

.so-eyebrow-sep {
  color: var(--so-outline-variant);
}

.so-eyebrow-sub {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  font-weight: 600;
  color: var(--so-on-surface-variant);
}

.so-display-title {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: clamp(2.1rem, 4.4vw, 3.45rem);
  line-height: 1.09;
  letter-spacing: -0.025em;
  color: var(--so-primary);
  max-width: 980px;
  text-wrap: balance;
}

.so-lead {
  font-size: 1.08rem;
  line-height: 1.65;
  color: var(--so-on-surface-variant);
  max-width: 720px;
  text-wrap: balance;
}

.so-trust-caption {
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-weight: 700;
  color: var(--so-on-surface-variant);
}

.so-trust-logos {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 0.9rem 2rem;
  opacity: 0.8;
}

.so-trust-item {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-family: var(--so-font-display);
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--so-primary);
  white-space: nowrap;
}

/* Mission Console Mockup */
.so-console {
  max-width: 1180px;
  border-radius: 0.85rem;
  overflow: hidden;
  background: var(--so-surface-lowest);
  box-shadow: 0 22px 50px rgba(11, 28, 48, 0.14);
}

.so-console-bar {
  background: var(--so-primary);
  color: #ffffff;
  padding: 0.75rem 1rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.so-win-dot {
  width: 0.72rem;
  height: 0.72rem;
  border-radius: 999px;
}
.so-dot-red {
  background: var(--so-error);
}
.so-dot-orange {
  background: var(--so-secondary-container);
}
.so-dot-mint {
  background: var(--so-primary-fixed-dim);
}

.so-console-divider {
  width: 1px;
  height: 1rem;
  background: var(--so-primary-container);
}

.so-console-title {
  font-size: 0.72rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--so-surface);
}

.so-console-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.9rem;
  font-size: 0.7rem;
  font-weight: 600;
  color: var(--so-on-primary-container);
}

.so-console-clock {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  background: var(--so-primary-container);
  color: var(--so-primary-fixed);
  padding: 0.18rem 0.45rem;
  border-radius: 0.25rem;
}

.so-status-dot-dark {
  width: 0.55rem;
  height: 0.55rem;
  border-radius: 999px;
  background: var(--so-primary-container);
}

.so-console-body {
  padding: 1.25rem;
  background: var(--so-surface-low);
}

.so-panel {
  background: var(--so-surface-lowest);
  border-radius: 0.6rem;
  padding: 1rem;
  box-shadow: 0 1px 4px rgba(11, 28, 48, 0.06);
}

.so-panel-title {
  font-family: var(--so-font-display);
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--so-primary);
}

.so-panel-subhead {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--so-primary);
}

.so-chip-blue {
  background: var(--so-surface-high);
  color: var(--so-primary);
  font-size: 0.68rem;
  font-weight: 700;
  padding: 0.28rem 0.55rem;
  border-radius: 0.3rem;
}

.so-chip-orange {
  display: inline-flex;
  align-items: center;
  gap: 0.2rem;
  background: var(--so-secondary-fixed);
  color: var(--so-on-secondary-fixed-variant);
  font-size: 0.68rem;
  font-weight: 700;
  padding: 0.28rem 0.55rem;
  border-radius: 0.3rem;
}

.so-chip-mint {
  background: var(--so-primary-fixed);
  color: #002114;
  font-size: 0.68rem;
  font-weight: 700;
  padding: 0.25rem 0.55rem;
  border-radius: 0.3rem;
}

.so-elev-box {
  background: var(--so-surface-container);
  border-radius: 0.5rem;
  padding: 0.85rem;
}

.so-elev-labels {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.35rem;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.68rem;
  color: var(--so-on-surface-variant);
  margin-bottom: 0.35rem;
}

.so-elev-chart {
  position: relative;
  height: 140px;
  width: 100%;
}

.so-elev-tooltip {
  position: absolute;
  top: 0.35rem;
  left: 50%;
  transform: translateX(-50%);
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  background: var(--so-inverse-surface);
  color: var(--so-inverse-on-surface);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.68rem;
  padding: 0.35rem 0.7rem;
  border-radius: 0.3rem;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22);
  white-space: nowrap;
  max-width: calc(100% - 1rem);
  overflow: hidden;
  text-overflow: ellipsis;
}

.so-tooltip-dot {
  width: 0.48rem;
  height: 0.48rem;
  border-radius: 999px;
  background: var(--so-secondary-container);
  flex-shrink: 0;
}

.so-mini-stat {
  background: var(--so-surface-lowest);
  border-radius: 0.35rem;
  padding: 0.5rem 0.4rem;
}

.so-mini-label {
  font-size: 0.65rem;
  font-weight: 600;
  color: var(--so-on-surface-variant);
}

.so-mini-val {
  font-family: var(--so-font-display);
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--so-on-surface);
}

.so-muted-mono {
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--so-on-surface-variant);
}

.so-trail-mix {
  flex: 1;
  min-height: 185px;
  border-radius: 0.5rem;
  padding: 1rem;
  background: linear-gradient(145deg, #012d1d 0%, #1b4332 62%, #0f3626 100%);
  color: #f8f9ff;
  display: flex;
  flex-direction: column;
}

.so-mix-row {
  background: rgba(248, 249, 255, 0.94);
  border-radius: 0.45rem;
  padding: 0.7rem 0.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.4rem;
  text-align: center;
}

.so-mix-label {
  font-size: 0.68rem;
  font-weight: 700;
  color: var(--so-primary);
}

.so-lifecycle-strip {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(193, 236, 212, 0.22);
  border-radius: 0.45rem;
  padding: 0.65rem 0.85rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.so-lifecycle-label {
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--so-primary-fixed);
}

.so-life-pill {
  font-size: 0.68rem;
  font-weight: 700;
  padding: 0.22rem 0.58rem;
  border-radius: 999px;
}

.so-life-open {
  background: var(--so-primary-fixed);
  color: #002114;
}

.so-life-ongoing {
  background: var(--so-secondary-container);
  color: #ffffff;
}

.so-life-done {
  background: rgba(248, 249, 255, 0.9);
  color: var(--so-primary);
}

.so-life-arrow {
  color: var(--so-primary-fixed-dim);
  font-weight: 700;
}

.so-trail-lock-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: rgba(248, 249, 255, 0.94);
  color: var(--so-primary);
  padding: 0.32rem 0.65rem;
  border-radius: 0.3rem;
  font-size: 0.68rem;
  font-weight: 700;
}

.so-trail-meta {
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--so-primary-fixed-dim);
}

.so-vital-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.6rem;
  border-radius: 0.45rem;
  background: var(--so-surface-low);
}

.so-vital-row-warn {
  background: rgba(255, 219, 205, 0.6);
}

.so-avatar {
  width: 1.8rem;
  height: 1.8rem;
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 0.7rem;
  font-weight: 700;
  flex-shrink: 0;
}

.so-avatar-primary {
  background: var(--so-primary);
  color: #ffffff;
}
.so-avatar-soft {
  background: var(--so-surface-highest);
  color: var(--so-primary);
}
.so-avatar-orange {
  background: var(--so-secondary);
  color: #ffffff;
}

.so-vital-name {
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--so-on-surface);
}
.so-vital-sub {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.66rem;
  color: var(--so-on-surface-variant);
}

.so-vital-pill {
  font-size: 0.66rem;
  font-weight: 700;
  padding: 0.22rem 0.5rem;
  border-radius: 0.3rem;
  white-space: nowrap;
}

.so-pill-mint {
  background: var(--so-primary-fixed-dim);
  color: #002114;
}
.so-pill-orange {
  background: var(--so-secondary-container);
  color: #ffffff;
}

.so-roster-note {
  display: flex;
  align-items: flex-start;
  gap: 0.45rem;
  padding: 0.55rem 0.65rem;
  border-radius: 0.4rem;
  background: var(--so-surface-container);
  font-size: 0.72rem;
  color: var(--so-on-surface-variant);
}

.so-ops-desc {
  font-size: 0.75rem;
  color: var(--so-on-surface-variant);
}

.so-ops-row {
  display: flex;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.38rem 0.55rem;
  border-radius: 0.3rem;
  background: var(--so-surface-low);
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.7rem;
  color: var(--so-on-surface-variant);
}

.so-ops-row strong {
  color: var(--so-primary);
}

.so-btn-soft {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  padding: 0.58rem 0.9rem;
  border-radius: 0.45rem;
  border: 0;
  background: var(--so-surface-container);
  color: var(--so-primary);
  font-size: 0.8rem;
  font-weight: 700;
  text-decoration: none;
  cursor: pointer;
  transition: background-color 0.16s ease;
}

.so-btn-soft:hover {
  background: var(--so-surface-high);
  color: var(--so-primary);
}

/* Sections */
.so-section {
  padding: clamp(3.5rem, 6vw, 5.25rem) 0;
}

.so-eyebrow {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--so-secondary);
}

.so-section-title {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: clamp(1.55rem, 3vw, 2.1rem);
  line-height: 1.2;
  letter-spacing: -0.015em;
  color: var(--so-primary);
}

.so-section-side {
  max-width: 480px;
  font-size: 0.9rem;
  line-height: 1.6;
  color: var(--so-on-surface-variant);
}

/* Pillars */
.so-pillar-card {
  background: var(--so-surface-lowest);
  border-radius: 0.75rem;
  overflow: hidden;
  box-shadow: 0 2px 10px rgba(11, 28, 48, 0.05);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  transition: box-shadow 0.2s ease, transform 0.2s ease;
}

.so-pillar-card:hover {
  box-shadow: 0 12px 28px rgba(11, 28, 48, 0.09);
  transform: translateY(-2px);
}

.so-pillar-body {
  padding: 1.5rem;
}

.so-pillar-icon {
  width: 3rem;
  height: 3rem;
  border-radius: 0.55rem;
  background: var(--so-surface-high);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 1.25rem;
}

.so-pillar-title {
  font-family: var(--so-font-display);
  font-size: 1.12rem;
  font-weight: 700;
  color: var(--so-primary);
  margin-bottom: 0.6rem;
}

.so-pillar-text {
  font-size: 0.85rem;
  line-height: 1.6;
  color: var(--so-on-surface-variant);
  margin-bottom: 0;
}

.so-pillar-foot {
  padding: 0.85rem 1.25rem;
  background: var(--so-surface-low);
  display: flex;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.72rem;
  font-weight: 700;
  color: var(--so-primary);
}

/* Live Treks */
.so-link-action {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--so-secondary);
  text-decoration: none;
}
.so-link-action:hover {
  text-decoration: underline;
}

.so-empty-state {
  background: var(--so-surface-low);
  border: 1px dashed var(--so-outline-variant);
  border-radius: 0.75rem;
  padding: 3rem 1.5rem;
  text-align: center;
  color: var(--so-on-surface-variant);
}

.so-trek-card {
  background: var(--so-surface-lowest);
  border: 1px solid var(--so-surface-container);
  border-radius: 0.75rem;
  padding: 1.25rem;
  box-shadow: 0 2px 10px rgba(11, 28, 48, 0.05);
  display: flex;
  flex-direction: column;
}

.so-trek-name {
  font-family: var(--so-font-display);
  font-size: 1rem;
  font-weight: 700;
  color: var(--so-primary);
}

.so-trek-meta {
  font-size: 0.8rem;
  color: var(--so-on-surface-variant);
}

.so-diff-badge {
  font-size: 0.68rem;
  font-weight: 700;
  padding: 0.22rem 0.55rem;
  border-radius: 0.3rem;
}
.so-diff-easy {
  background: var(--so-primary-fixed);
  color: #002114;
}
.so-diff-mod {
  background: var(--so-secondary-fixed);
  color: #7c2e00;
}
.so-diff-hard {
  background: #ffdad6;
  color: #93000a;
}
.so-diff-default {
  background: var(--so-surface-container);
  color: var(--so-on-surface);
}

.so-slot-badge {
  font-size: 0.68rem;
  font-weight: 600;
  padding: 0.22rem 0.55rem;
  border-radius: 0.3rem;
  background: var(--so-surface-low);
  color: var(--so-on-surface);
}

.so-trek-dates {
  font-size: 0.78rem;
  color: var(--so-on-surface);
}

.so-trek-desc {
  font-size: 0.82rem;
  line-height: 1.5;
  color: var(--so-on-surface-variant);
}

.so-trek-foot {
  border-top: 1px solid var(--so-surface-container);
}

/* Metrics Band */
.so-metrics-band {
  background: var(--so-primary);
  color: #ffffff;
  padding: 4.25rem 0 3rem;
}

.so-metric-num {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: clamp(2.1rem, 4vw, 3.1rem);
  letter-spacing: -0.025em;
  line-height: 1.1;
  margin-bottom: 0.5rem;
}

.so-metric-label {
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--so-primary-fixed-dim);
}

.so-metric-sub {
  font-size: 0.75rem;
  color: var(--so-on-primary-container);
  margin-top: 0.25rem;
}

.so-live-db-strip {
  border-top: 1px solid rgba(27, 67, 50, 0.85);
  font-size: 0.8rem;
  color: var(--so-primary-fixed-dim);
}

.so-live-db-strip strong {
  color: #ffffff;
}

/* Testimonial */
.so-testimonial-card {
  max-width: 1120px;
  background: var(--so-surface-lowest);
  border-radius: 1rem;
  overflow: hidden;
  box-shadow: 0 12px 32px rgba(11, 28, 48, 0.08);
}

.so-testimonial-media {
  position: relative;
  min-height: 330px;
  background-color: #012d1d;
  overflow: hidden;
}

.so-crest-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}

.so-media-crest-badge {
  position: absolute;
  top: 1.25rem;
  left: 1.25rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: rgba(1, 45, 29, 0.55);
  border-radius: 999px;
  padding: 0.25rem;
}

.so-media-badge {
  position: absolute;
  left: 1rem;
  bottom: 1rem;
  background: rgba(1, 45, 29, 0.9);
  border: 1px solid rgba(193, 236, 212, 0.25);
  color: #ffffff;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.7rem;
  padding: 0.35rem 0.65rem;
  border-radius: 0.3rem;
  letter-spacing: 0.05em;
}

.so-verified-tag {
  font-size: 0.7rem;
  font-weight: 700;
  color: var(--so-on-surface-variant);
}

.so-quote {
  font-family: var(--so-font-display);
  font-weight: 600;
  font-size: clamp(1.1rem, 2vw, 1.45rem);
  line-height: 1.5;
  color: var(--so-primary);
}

.so-avatar-lg {
  width: 3rem;
  height: 3rem;
  border-radius: 999px;
  background: var(--so-primary-container);
  color: var(--so-on-primary-container);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 1.05rem;
  flex-shrink: 0;
}

.so-cred-tag {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--so-secondary);
}

.so-impact-strip {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem 1rem;
  padding: 0.75rem 0.95rem;
  border-radius: 0.45rem;
  background: var(--so-surface-low);
  font-size: 0.75rem;
  color: var(--so-on-surface-variant);
}

/* Pricing */
.so-price-card {
  position: relative;
  background: var(--so-surface-lowest);
  border-radius: 0.85rem;
  padding: 1.75rem;
  box-shadow: 0 2px 10px rgba(11, 28, 48, 0.06);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.so-price-featured {
  box-shadow: 0 20px 44px rgba(1, 45, 29, 0.14);
  transform: translateY(-6px);
}

.so-popular-badge {
  position: absolute;
  top: -0.8rem;
  left: 50%;
  transform: translateX(-50%);
  background: var(--so-secondary);
  color: #ffffff;
  font-size: 0.65rem;
  font-weight: 700;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  padding: 0.3rem 0.9rem;
  border-radius: 999px;
  white-space: nowrap;
}

.so-price-title {
  font-family: var(--so-font-display);
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--so-primary);
  margin-bottom: 0.25rem;
}

.so-price-sub {
  font-size: 0.78rem;
  color: var(--so-on-surface-variant);
  margin-bottom: 0;
}

.so-role-subbadge {
  font-size: 0.66rem;
  font-weight: 700;
  padding: 0.22rem 0.55rem;
  border-radius: 999px;
  background: var(--so-surface-high);
  color: var(--so-primary);
  white-space: nowrap;
}

.so-role-subbadge-accent {
  background: var(--so-secondary-fixed);
  color: var(--so-on-secondary-fixed-variant);
}

.so-price-num {
  font-family: var(--so-font-display);
  font-size: 2.15rem;
  font-weight: 700;
  color: var(--so-primary);
}

.so-price-note {
  font-size: 0.7rem;
  color: var(--so-on-surface-variant);
}

.so-price-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
  font-size: 0.8rem;
  color: var(--so-on-surface);
}

.so-price-list li {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

/* Closing CTA */
.so-cta-banner {
  position: relative;
  max-width: 1120px;
  border-radius: 1rem;
  background: linear-gradient(135deg, #012d1d 0%, #1b4332 52%, #012d1d 100%);
  color: #ffffff;
  padding: clamp(2rem, 4.5vw, 3.5rem);
  overflow: hidden;
  box-shadow: 0 20px 50px rgba(1, 45, 29, 0.26);
}

.so-cta-glow {
  position: absolute;
  right: -80px;
  bottom: -80px;
  width: 340px;
  height: 340px;
  border-radius: 999px;
  background: rgba(253, 108, 26, 0.22);
  filter: blur(70px);
}

.so-cta-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: var(--so-secondary-container);
  color: #ffffff;
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  padding: 0.28rem 0.7rem;
  border-radius: 0.3rem;
}

.so-cta-title {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: clamp(1.65rem, 3.2vw, 2.3rem);
  color: var(--so-surface);
}

.so-cta-text {
  font-size: 1rem;
  color: var(--so-primary-fixed-dim);
}

.so-cta-ghost {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 0.45rem;
  border: 1px solid rgba(193, 236, 212, 0.45);
  background: rgba(255, 255, 255, 0.08);
  color: #f8f9ff;
  font-size: 0.9rem;
  font-weight: 600;
  transition: background-color 0.16s ease, border-color 0.16s ease;
}

.so-cta-ghost:hover {
  background: rgba(255, 255, 255, 0.16);
  border-color: rgba(193, 236, 212, 0.8);
  color: #ffffff;
}

.so-cta-assurances {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem 1.5rem;
  font-size: 0.75rem;
  color: var(--so-primary-fixed-dim);
}

.so-cta-assurances > span {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

/* Footer */
.so-footer {
  background: var(--so-surface-low);
  color: var(--so-on-surface);
  padding: 4rem 0 2.5rem;
}

.so-footer-brand {
  font-family: var(--so-font-display);
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--so-primary);
}

.so-footer-desc {
  font-size: 0.84rem;
  line-height: 1.6;
  color: var(--so-on-surface-variant);
  max-width: 340px;
}

.so-cert-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.3rem 0.6rem;
  border-radius: 0.3rem;
  background: var(--so-surface);
  color: var(--so-on-surface);
  font-size: 0.66rem;
  font-weight: 700;
  box-shadow: 0 1px 3px rgba(11, 28, 48, 0.06);
}

.so-footer-heading {
  font-family: var(--so-font-display);
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--so-primary);
  margin-bottom: 0.85rem;
}

.so-footer-link {
  display: block;
  font-size: 0.82rem;
  color: var(--so-on-surface-variant);
  text-decoration: none;
  margin-bottom: 0.5rem;
}

.so-footer-link:hover {
  color: var(--so-primary);
}

.so-footer-hq {
  display: flex;
  align-items: flex-start;
  gap: 0.4rem;
  font-size: 0.78rem;
  color: var(--so-on-surface-variant);
}

.so-footer-bottom {
  border-top: 1px solid var(--so-surface-container);
  padding-top: 1.5rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem 1.5rem;
  font-size: 0.75rem;
  color: var(--so-on-surface-variant);
}

@media (max-width: 991.98px) {
  .so-price-featured {
    transform: none;
  }
}
</style>
