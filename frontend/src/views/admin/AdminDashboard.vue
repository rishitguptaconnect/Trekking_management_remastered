<script setup>
import Chart from "chart.js/auto";
import { nextTick, onBeforeUnmount, onMounted, onUnmounted, ref } from "vue";
import api from "../../services/api";
import toast from "../../store/toast";

const stats = ref(null);
const loading = ref(true);
const errorMessage = ref("");
const jobFeedback = ref("");
const triggeringJob = ref(false);

const popularCanvas = ref(null);
const statusCanvas = ref(null);
const monthlyCanvas = ref(null);

let popularChartInstance = null;
let statusChartInstance = null;
let monthlyChartInstance = null;
let feedbackTimer = null;

function clearJobFeedback() {
  if (feedbackTimer !== null) {
    clearTimeout(feedbackTimer);
    feedbackTimer = null;
  }
  jobFeedback.value = "";
}

function showJobFeedback(message) {
  clearJobFeedback();
  jobFeedback.value = message;
  feedbackTimer = setTimeout(() => {
    jobFeedback.value = "";
    feedbackTimer = null;
  }, 4000);
}

function destroyCharts() {
  if (popularChartInstance) {
    popularChartInstance.destroy();
    popularChartInstance = null;
  }
  if (statusChartInstance) {
    statusChartInstance.destroy();
    statusChartInstance = null;
  }
  if (monthlyChartInstance) {
    monthlyChartInstance.destroy();
    monthlyChartInstance = null;
  }
}

function renderCharts() {
  destroyCharts();
  if (!stats.value) return;

  const popList = stats.value.popular_treks || [];
  if (popularCanvas.value && popList.length) {
    popularChartInstance = new Chart(popularCanvas.value, {
      type: "bar",
      data: {
        labels: popList.map((t) =>
          t.name.length > 18 ? `${t.name.slice(0, 18)}…` : t.name
        ),
        datasets: [
          {
            label: "Active / Completed Bookings",
            data: popList.map((t) => t.booked_count),
            backgroundColor: "#012d1d",
            hoverBackgroundColor: "#fd6c1a",
            borderRadius: 6,
            maxBarThickness: 38,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#eff4ff" } },
          x: { grid: { display: false } },
        },
      },
    });
  }

  const dist =
    stats.value.status_distribution || stats.value.treks_by_status || {};
  const statusKeys = [
    "Pending",
    "Approved",
    "Open",
    "Closed",
    "Ongoing",
    "Completed",
  ];
  const statusValues = statusKeys.map((k) => dist[k] || 0);
  const totalStatusCount = statusValues.reduce((a, b) => a + b, 0);

  if (statusCanvas.value && totalStatusCount > 0) {
    statusChartInstance = new Chart(statusCanvas.value, {
      type: "doughnut",
      data: {
        labels: statusKeys,
        datasets: [
          {
            data: statusValues,
            backgroundColor: [
              "#fd6c1a",
              "#86af99",
              "#1b4332",
              "#717973",
              "#2f3d51",
              "#012d1d",
            ],
            borderWidth: 2,
            borderColor: "#ffffff",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "62%",
        plugins: {
          legend: {
            position: "bottom",
            labels: { boxWidth: 10, padding: 12, font: { size: 11 } },
          },
        },
      },
    });
  }

  const monthly = stats.value.monthly_bookings || { labels: [], counts: [] };
  if (monthlyCanvas.value && monthly.labels?.length) {
    monthlyChartInstance = new Chart(monthlyCanvas.value, {
      type: "line",
      data: {
        labels: monthly.labels,
        datasets: [
          {
            label: "Trekker Participations",
            data: monthly.counts,
            borderColor: "#1b4332",
            backgroundColor: "rgba(27, 67, 50, 0.12)",
            fill: true,
            tension: 0.35,
            pointRadius: 4,
            pointBackgroundColor: "#fd6c1a",
            pointBorderColor: "#ffffff",
            pointBorderWidth: 2,
            pointHoverRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#eff4ff" } },
          x: { grid: { display: false } },
        },
      },
    });
  }
}

function statusBadgeClass(status) {
  const map = {
    Pending: "so-badge-orange",
    Approved: "so-badge-blue",
    Open: "so-badge-mint",
    Closed: "so-badge-slate",
    Ongoing: "so-badge-blue",
    Completed: "so-badge-dark",
    Booked: "so-badge-mint",
    Cancelled: "so-badge-red",
  };
  return map[status] || "so-badge-slate";
}

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "so-badge-mint";
  if (diff === "Moderate") return "so-badge-orange";
  if (diff === "Hard") return "so-badge-red";
  return "so-badge-slate";
}

function formatDateTime(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString();
}

async function fetchDashboard() {
  loading.value = true;
  errorMessage.value = "";
  clearJobFeedback();
  try {
    stats.value = await api.get("/admin/dashboard");
    await nextTick();
    renderCharts();
  } catch (err) {
    errorMessage.value = err.message || "Failed to load admin dashboard.";
  } finally {
    loading.value = false;
  }
}

async function triggerJob(endpoint, payload = {}) {
  clearJobFeedback();
  errorMessage.value = "";
  triggeringJob.value = true;
  try {
    const res = await api.post(endpoint, payload);
    const cleanMessage = endpoint.includes("monthly-report")
      ? "Monthly activity report has been queued and will be sent shortly."
      : endpoint.includes("daily-reminders")
        ? "Daily trek reminders have been queued and will be sent shortly."
        : res.message || "Background job has been queued.";
    showJobFeedback(cleanMessage);
    toast.info(cleanMessage);
  } catch (err) {
    errorMessage.value = err.message || "Failed to enqueue background job.";
    toast.error(errorMessage.value);
  } finally {
    triggeringJob.value = false;
  }
}

function triggerCurrentMonthReport() {
  const now = new Date();
  triggerJob("/admin/jobs/monthly-report", {
    year: now.getFullYear(),
    month: now.getMonth() + 1,
  });
}

onMounted(fetchDashboard);
onBeforeUnmount(clearJobFeedback);
onUnmounted(destroyCharts);
</script>

<template>
  <div>
    <!-- Page Header -->
    <div class="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
      <div>
        <span class="so-eyebrow-sm">Command Overview</span>
        <h1 class="so-page-title">Operations &amp; Dispatch</h1>
        <p class="so-page-sub">
          Live expedition telemetry, Chart.js analytics, and scheduled Celery jobs
        </p>
      </div>
      <div class="d-flex flex-wrap gap-2">
        <button
          type="button"
          class="so-btn-outline"
          :disabled="loading"
          @click="fetchDashboard"
        >
          <span class="material-symbols-outlined" style="font-size: 1.05rem">refresh</span>
          {{ loading ? "Refreshing..." : "Refresh" }}
        </button>
        <RouterLink to="/admin/treks" class="so-btn-primary">
          <span class="material-symbols-outlined" style="font-size: 1.05rem">add</span>
          New Trek
        </RouterLink>
      </div>
    </div>

    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>
    <div
      v-if="jobFeedback"
      class="alert alert-info alert-dismissible py-2 d-flex align-items-center justify-content-between"
      role="status"
    >
      <span>{{ jobFeedback }}</span>
      <button
        type="button"
        class="btn-close position-static ms-3 p-1"
        aria-label="Dismiss notification"
        @click="clearJobFeedback"
      ></button>
    </div>

    <div v-if="loading && !stats" class="so-card p-5 text-center text-muted">
      Loading dashboard metrics...
    </div>

    <template v-else-if="stats">
      <!-- 5 KPI Cards -->
      <div class="row g-3 mb-4">
        <div class="col-sm-6 col-xl">
          <div class="so-kpi-card so-kpi-accent-primary">
            <div class="d-flex justify-content-between align-items-start gap-2">
              <span class="so-kpi-label">Total Treks</span>
              <span class="so-kpi-icon">
                <span class="material-symbols-outlined" style="font-size: 1.15rem">terrain</span>
              </span>
            </div>
            <div class="so-kpi-value">{{ stats.total_treks }}</div>
            <RouterLink to="/admin/treks" class="so-kpi-sub text-decoration-none fw-semibold" style="color: #1b4332">
              Manage treks &rarr;
            </RouterLink>
          </div>
        </div>

        <div class="col-sm-6 col-xl">
          <div
            class="so-kpi-card"
            :class="stats.unassigned_treks > 0 ? 'so-kpi-accent-orange' : 'so-kpi-accent-mint'"
          >
            <div class="d-flex justify-content-between align-items-start gap-2">
              <span class="so-kpi-label">Unassigned Treks</span>
              <span
                class="so-kpi-icon"
                :class="stats.unassigned_treks > 0 ? 'so-kpi-icon-orange' : 'so-kpi-icon-mint'"
              >
                <span class="material-symbols-outlined" style="font-size: 1.15rem">warning</span>
              </span>
            </div>
            <div
              class="so-kpi-value"
              :style="{ color: stats.unassigned_treks > 0 ? '#a33e00' : '#012d1d' }"
            >
              {{ stats.unassigned_treks }}
            </div>
            <RouterLink to="/admin/treks" class="so-kpi-sub text-decoration-none fw-semibold" style="color: #a33e00">
              Assign staff &rarr;
            </RouterLink>
          </div>
        </div>

        <div class="col-sm-6 col-xl">
          <div class="so-kpi-card">
            <div class="d-flex justify-content-between align-items-start gap-2">
              <span class="so-kpi-label">Trek Staff</span>
              <span class="so-kpi-icon">
                <span class="material-symbols-outlined" style="font-size: 1.15rem">badge</span>
              </span>
            </div>
            <div class="so-kpi-value">{{ stats.total_staff }}</div>
            <RouterLink to="/admin/staff" class="so-kpi-sub text-decoration-none fw-semibold" style="color: #1b4332">
              Manage staff &rarr;
            </RouterLink>
          </div>
        </div>

        <div class="col-sm-6 col-xl">
          <div class="so-kpi-card">
            <div class="d-flex justify-content-between align-items-start gap-2">
              <span class="so-kpi-label">Trekkers</span>
              <span class="so-kpi-icon so-kpi-icon-mint">
                <span class="material-symbols-outlined" style="font-size: 1.15rem">group</span>
              </span>
            </div>
            <div class="so-kpi-value">{{ stats.total_users }}</div>
            <RouterLink to="/admin/users" class="so-kpi-sub text-decoration-none fw-semibold" style="color: #1b4332">
              Manage trekkers &rarr;
            </RouterLink>
          </div>
        </div>

        <div class="col-sm-6 col-xl">
          <div class="so-kpi-card">
            <div class="d-flex justify-content-between align-items-start gap-2">
              <span class="so-kpi-label">Bookings</span>
              <span class="so-kpi-icon">
                <span class="material-symbols-outlined" style="font-size: 1.15rem">receipt_long</span>
              </span>
            </div>
            <div class="so-kpi-value">{{ stats.total_bookings }}</div>
            <RouterLink to="/admin/bookings" class="so-kpi-sub text-decoration-none fw-semibold" style="color: #1b4332">
              View history &rarr;
            </RouterLink>
          </div>
        </div>
      </div>

      <!-- Charts Row -->
      <div class="row g-4 mb-4">
        <div class="col-lg-4">
          <div class="so-card h-100">
            <div class="so-card-header">
              <h2 class="so-card-title">Most Popular Treks</h2>
              <span class="so-badge so-badge-blue">Active / Completed</span>
            </div>
            <div class="p-3">
              <div v-if="!stats.popular_treks?.length" class="text-center text-muted py-5 small">
                No trek data available yet.
              </div>
              <div v-else style="position: relative; height: 245px">
                <canvas
                  ref="popularCanvas"
                  role="img"
                  aria-label="Bar chart of most popular treks by booking count"
                ></canvas>
              </div>
            </div>
          </div>
        </div>

        <div class="col-lg-4">
          <div class="so-card h-100">
            <div class="so-card-header">
              <h2 class="so-card-title">Trek Status Distribution</h2>
              <span class="so-badge so-badge-mint">Live</span>
            </div>
            <div class="p-3">
              <div v-if="stats.total_treks === 0" class="text-center text-muted py-5 small">
                No treks created yet.
              </div>
              <div v-else style="position: relative; height: 245px">
                <canvas
                  ref="statusCanvas"
                  role="img"
                  aria-label="Doughnut chart of trek counts grouped by status"
                ></canvas>
              </div>
            </div>
          </div>
        </div>

        <div class="col-lg-4">
          <div class="so-card h-100">
            <div class="so-card-header">
              <h2 class="so-card-title">Monthly Participation (6M)</h2>
              <span class="so-badge so-badge-orange">Trend</span>
            </div>
            <div class="p-3">
              <div style="position: relative; height: 245px">
                <canvas
                  ref="monthlyCanvas"
                  role="img"
                  aria-label="Line chart of monthly trek booking participations over the last 6 months"
                ></canvas>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Status & Difficulty Breakdown -->
      <div class="row g-3 mb-4">
        <div class="col-md-7">
          <div class="so-card h-100">
            <div class="so-card-header">
              <h2 class="so-card-title">Treks by Status</h2>
            </div>
            <div class="p-3 d-flex flex-wrap gap-2 align-items-center">
              <div
                v-for="(count, status) in stats.treks_by_status"
                :key="status"
                class="d-inline-flex align-items-center gap-2 px-3 py-2 rounded-2"
                style="background: #eff4ff"
              >
                <span class="so-badge" :class="statusBadgeClass(status)">
                  {{ status }}
                </span>
                <span class="fw-bold" style="color: #012d1d">{{ count }}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="col-md-5">
          <div class="so-card h-100">
            <div class="so-card-header">
              <h2 class="so-card-title">Treks by Difficulty</h2>
            </div>
            <div class="p-3 d-flex flex-wrap gap-2 align-items-center">
              <div
                v-for="(count, diff) in stats.treks_by_difficulty"
                :key="diff"
                class="d-inline-flex align-items-center gap-2 px-3 py-2 rounded-2"
                style="background: #eff4ff"
              >
                <span class="so-badge" :class="difficultyBadgeClass(diff)">
                  {{ diff }}
                </span>
                <span class="fw-bold" style="color: #012d1d">{{ count }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Snapshot Tables -->
      <div class="row g-4 mb-4">
        <div class="col-lg-6">
          <div class="so-card h-100">
            <div class="so-card-header">
              <h2 class="so-card-title">Top 5 Popular Treks</h2>
              <RouterLink to="/admin/treks" class="small fw-semibold text-decoration-none" style="color: #a33e00">
                View all &rarr;
              </RouterLink>
            </div>
            <div tabindex="0" role="region" aria-label="Popular treks" class="so-table-wrap">
              <table class="so-table">
                <thead>
                  <tr>
                    <th scope="col">Trek</th>
                    <th scope="col">Difficulty</th>
                    <th scope="col">Status</th>
                    <th scope="col">Booked</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="!stats.popular_treks.length">
                    <td colspan="4" class="text-center text-muted py-4">
                      No treks created yet.
                    </td>
                  </tr>
                  <tr v-for="trek in stats.popular_treks" :key="trek.id">
                    <th scope="row">
                      <div class="fw-bold" style="color: #012d1d">{{ trek.name }}</div>
                      <div class="text-muted small fw-normal">{{ trek.location }}</div>
                    </th>
                    <td>
                      <span class="so-badge" :class="difficultyBadgeClass(trek.difficulty)">
                        {{ trek.difficulty }}
                      </span>
                    </td>
                    <td>
                      <span class="so-badge" :class="statusBadgeClass(trek.status)">
                        {{ trek.status }}
                      </span>
                    </td>
                    <td class="fw-semibold">
                      {{ trek.booked_count }} <span class="text-muted fw-normal">/ {{ trek.total_slots }}</span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="col-lg-6">
          <div class="so-card h-100">
            <div class="so-card-header">
              <h2 class="so-card-title">Latest 5 Bookings</h2>
              <RouterLink to="/admin/bookings" class="small fw-semibold text-decoration-none" style="color: #a33e00">
                View all &rarr;
              </RouterLink>
            </div>
            <div tabindex="0" role="region" aria-label="Recent bookings" class="so-table-wrap">
              <table class="so-table">
                <thead>
                  <tr>
                    <th scope="col">ID</th>
                    <th scope="col">Trekker</th>
                    <th scope="col">Trek</th>
                    <th scope="col">Status</th>
                    <th scope="col">Booked At</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="!stats.recent_bookings.length">
                    <td colspan="5" class="text-center text-muted py-4">
                      No bookings recorded yet.
                    </td>
                  </tr>
                  <tr v-for="booking in stats.recent_bookings" :key="booking.id">
                    <th scope="row" class="fw-semibold">#{{ booking.id }}</th>
                    <td>{{ booking.user?.full_name || `User #${booking.user_id}` }}</td>
                    <td>{{ booking.trek?.name || `Trek #${booking.trek_id}` }}</td>
                    <td>
                      <span class="so-badge" :class="statusBadgeClass(booking.status)">
                        {{ booking.status }}
                      </span>
                    </td>
                    <td class="small text-muted">{{ formatDateTime(booking.booking_date) }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <!-- Scheduled Celery Jobs -->
      <div class="so-card" style="border-left: 4px solid #1b4332">
        <div class="p-4 d-flex flex-wrap justify-content-between align-items-center gap-3">
          <div>
            <div class="d-flex align-items-center gap-2 mb-1">
              <span class="material-symbols-outlined" style="color: #a33e00; font-size: 1.2rem">schedule_send</span>
              <span class="so-card-title">Scheduled Celery Jobs (On-Demand Dispatch)</span>
            </div>
            <div class="text-muted small">
              Trigger daily trek reminders or monthly activity email reports immediately via Redis / Celery
            </div>
          </div>
          <div class="d-flex flex-wrap gap-2">
            <button
              type="button"
              class="so-btn-primary"
              :disabled="triggeringJob"
              @click="triggerJob('/admin/jobs/daily-reminders')"
            >
              <span class="material-symbols-outlined" style="font-size: 1rem">notifications_active</span>
              Run Daily Reminders
            </button>
            <button
              type="button"
              class="so-btn-outline"
              :disabled="triggeringJob"
              @click="triggerJob('/admin/jobs/monthly-report')"
            >
              Send Previous Month Report
            </button>
            <button
              type="button"
              class="so-btn-outline"
              :disabled="triggeringJob"
              @click="triggerCurrentMonthReport"
            >
              Send Current Month Report
            </button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
