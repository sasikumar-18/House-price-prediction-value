/**
 * HomeValue AI — Frontend Client Application
 * Handles UI state, model inference API integration, searchable autocomplete,
 * interactive Chart.js visualizations, and SQLite prediction history.
 */

document.addEventListener("DOMContentLoaded", () => {
  // =========================================================================
  // State Management
  // =========================================================================
  const state = {
    theme: localStorage.getItem("homevalue_theme") || "light",
    user: null,
    isAuthenticated: false,
    authToken: localStorage.getItem("homevalue_token") || null,
    locations: [],
    currentPrediction: null,
    insightsData: null,
    historyRecords: [],
    charts: {},
    activeSampleIndex: 0,
    samplePresets: [
      { location: "Whitefield", sqft: 1650, bhk: 3, bath: 2 },
      { location: "524226", sqft: 1200, bhk: 2, bath: 2 },
      { location: "Bandra West", sqft: 1100, bhk: 2, bath: 2 },
      { location: "Cyber City", sqft: 1850, bhk: 3, bath: 3 },
      { location: "Banjara Hills", sqft: 2400, bhk: 4, bath: 4 },
      { location: "Kothrud", sqft: 1250, bhk: 2, bath: 2 },
      { location: "Anna Nagar", sqft: 1600, bhk: 3, bath: 3 },
    ],
    historyPagination: {
      page: 1,
      limit: 10,
      totalPages: 1,
      total: 0,
      sortBy: "timestamp",
      sortOrder: "desc",
    },
    bhkFilter: "all",
    topLocSort: "volume",
  };

  // =========================================================================
  // DOM Elements
  // =========================================================================
  const elements = {
    themeToggle: document.getElementById("themeToggle"),
    systemStatus: document.getElementById("systemStatus"),

    // Auth & Navigation Elements
    guestNavButtons: document.getElementById("guestNavButtons"),
    navLoginBtn: document.getElementById("navLoginBtn"),
    navSignupBtn: document.getElementById("navSignupBtn"),
    userProfileNav: document.getElementById("userProfileNav"),
    userMenuBtn: document.getElementById("userMenuBtn"),
    userDropdownMenu: document.getElementById("userDropdownMenu"),
    navUserInitials: document.getElementById("navUserInitials"),
    navUserName: document.getElementById("navUserName"),
    dropdownUserFullName: document.getElementById("dropdownUserFullName"),
    dropdownUserEmail: document.getElementById("dropdownUserEmail"),
    dropdownDashboardLink: document.getElementById("dropdownDashboardLink"),
    dropdownHistoryLink: document.getElementById("dropdownHistoryLink"),
    dropdownLogoutBtn: document.getElementById("dropdownLogoutBtn"),
    navDashboardLink: document.getElementById("navDashboardLink"),
    navHistoryLink: document.getElementById("navHistoryLink"),

    // Auth Modal Elements
    authModal: document.getElementById("authModal"),
    closeAuthModalBtn: document.getElementById("closeAuthModalBtn"),
    tabBtnLogin: document.getElementById("tabBtnLogin"),
    tabBtnSignup: document.getElementById("tabBtnSignup"),
    modalLoginPanel: document.getElementById("modalLoginPanel"),
    modalSignupPanel: document.getElementById("modalSignupPanel"),
    modalAuthAlert: document.getElementById("modalAuthAlert"),
    modalAuthAlertText: document.getElementById("modalAuthAlertText"),
    modalLoginForm: document.getElementById("modalLoginForm"),
    modalLoginEmail: document.getElementById("modalLoginEmail"),
    modalLoginPassword: document.getElementById("modalLoginPassword"),
    modalRememberMe: document.getElementById("modalRememberMe"),
    modalSubmitLoginBtn: document.getElementById("modalSubmitLoginBtn"),
    modalLoginSpinner: document.getElementById("modalLoginSpinner"),
    modalLoginIcon: document.getElementById("modalLoginIcon"),
    modalLoginBtnText: document.getElementById("modalLoginBtnText"),
    modalForgotPwdLink: document.getElementById("modalForgotPwdLink"),
    modalToggleLoginPwdBtn: document.getElementById("modalToggleLoginPwdBtn"),
    modalLoginEyeIcon: document.getElementById("modalLoginEyeIcon"),
    modalSignupForm: document.getElementById("modalSignupForm"),
    modalSignupName: document.getElementById("modalSignupName"),
    modalSignupEmail: document.getElementById("modalSignupEmail"),
    modalSignupPassword: document.getElementById("modalSignupPassword"),
    modalSignupConfirmPassword: document.getElementById("modalSignupConfirmPassword"),
    modalSubmitSignupBtn: document.getElementById("modalSubmitSignupBtn"),
    modalSignupSpinner: document.getElementById("modalSignupSpinner"),
    modalSignupIcon: document.getElementById("modalSignupIcon"),
    modalSignupBtnText: document.getElementById("modalSignupBtnText"),
    modalToggleSignupPwdBtn: document.getElementById("modalToggleSignupPwdBtn"),
    modalSignupEyeIcon: document.getElementById("modalSignupEyeIcon"),

    // Predictor Notice Banners
    guestNoticeBanner: document.getElementById("guestNoticeBanner"),
    guestNoticeSignupLink: document.getElementById("guestNoticeSignupLink"),
    guestNoticeLoginLink: document.getElementById("guestNoticeLoginLink"),
    userNoticeBanner: document.getElementById("userNoticeBanner"),
    noticeUserName: document.getElementById("noticeUserName"),

    // History Guest Gate
    historyGuestGate: document.getElementById("historyGuestGate"),
    gateLoginBtn: document.getElementById("gateLoginBtn"),
    gateSignupBtn: document.getElementById("gateSignupBtn"),
    historyControlsBar: document.getElementById("historyControlsBar"),
    historyTablePanel: document.getElementById("historyTablePanel"),

    // User Dashboard Section
    dashboardSection: document.getElementById("dashboard"),
    dashAvatarInitials: document.getElementById("dashAvatarInitials"),
    dashUserGreeting: document.getElementById("dashUserGreeting"),
    dashUserEmail: document.getElementById("dashUserEmail"),
    dashTotalSaved: document.getElementById("dashTotalSaved"),
    dashMaxPrice: document.getElementById("dashMaxPrice"),
    dashAvgPPS: document.getElementById("dashAvgPPS"),
    dashTopLocation: document.getElementById("dashTopLocation"),
    dashRecentTableBody: document.getElementById("dashRecentTableBody"),
    dashLogoutBtn: document.getElementById("dashLogoutBtn"),
    statusLabel: document.getElementById("statusLabel"),
    mobileMenuBtn: document.getElementById("mobileMenuBtn"),
    closeDrawerBtn: document.getElementById("closeDrawerBtn"),
    mobileDrawer: document.getElementById("mobileDrawer"),
    drawerBackdrop: document.getElementById("drawerBackdrop"),
    toastContainer: document.getElementById("toastContainer"),

    // Form
    presetPills: document.querySelectorAll("#presetPillsList .preset-pill"),
    predictionForm: document.getElementById("predictionForm"),
    locationInput: document.getElementById("locationInput"),
    locationSuggestions: document.getElementById("locationSuggestions"),
    locationError: document.getElementById("locationError"),
    sqftInput: document.getElementById("sqftInput"),
    sqftSlider: document.getElementById("sqftSlider"),
    sqftLabel: document.getElementById("sqftLabel"),
    sqftChips: document.querySelectorAll(".sqft-chip"),
    sqftError: document.getElementById("sqftError"),
    bhkInput: document.getElementById("bhkInput"),
    bhkChips: document.querySelectorAll("#bhkChips .chip"),
    bhkError: document.getElementById("bhkError"),
    bathInput: document.getElementById("bathInput"),
    bathChips: document.querySelectorAll("#bathChips .chip"),
    bathError: document.getElementById("bathError"),
    settlementPills: document.querySelectorAll("#settlementSelectorGroup .settlement-pill"),
    settlementTypeInput: document.getElementById("settlementTypeInput"),
    formSettlementModeLabel: document.getElementById("formSettlementModeLabel"),

    // Valuation Mode Switcher & Land / Site Section
    modeTabHouse: document.getElementById("modeTabHouse"),
    modeTabLand: document.getElementById("modeTabLand"),
    valuationModeInput: document.getElementById("valuationModeInput"),
    houseBhkBathSection: document.getElementById("houseBhkBathSection"),
    landSpecSection: document.getElementById("landSpecSection"),
    landUnitSqYards: document.getElementById("landUnitSqYards"),
    landUnitCents: document.getElementById("landUnitCents"),
    landUnitGunthas: document.getElementById("landUnitGunthas"),
    landUnitAcres: document.getElementById("landUnitAcres"),

    submitPredictBtn: document.getElementById("submitPredictBtn"),
    predictSpinner: document.getElementById("predictSpinner"),
    predictBtnIcon: document.getElementById("predictBtnIcon"),
    predictBtnText: document.getElementById("predictBtnText"),
    predictStatusMsg: document.getElementById("predictStatusMsg"),
    sampleDataBtn: document.getElementById("sampleDataBtn"),
    resetFormBtn: document.getElementById("resetFormBtn"),

    // Result Card
    resultEmptyState: document.getElementById("resultEmptyState"),
    resultSkeleton: document.getElementById("resultSkeleton"),
    resultActiveState: document.getElementById("resultActiveState"),
    resultPriceLakhs: document.getElementById("resultPriceLakhs"),
    resultPriceRupees: document.getElementById("resultPriceRupees"),
    resultPricePerSqft: document.getElementById("resultPricePerSqft"),
    confidenceRange: document.getElementById("confidenceRange"),
    confidenceBar: document.getElementById("confidenceBar"),
    confidenceLevel: document.getElementById("confidenceLevel"),

    // Land Result Metrics
    landResultMetrics: document.getElementById("landResultMetrics"),
    landRateSqYard: document.getElementById("landRateSqYard"),
    landRateCent: document.getElementById("landRateCent"),
    landRateGuntha: document.getElementById("landRateGuntha"),
    landRateAcre: document.getElementById("landRateAcre"),

    summaryLocation: document.getElementById("summaryLocation"),
    summaryAddress: document.getElementById("summaryAddress"),
    summaryCoords: document.getElementById("summaryCoords"),
    summarySpecCoords: document.getElementById("summarySpecCoords"),
    summarySqft: document.getElementById("summarySqft"),
    summaryBhk: document.getElementById("summaryBhk"),
    summaryBath: document.getElementById("summaryBath"),
    summaryModelName: document.getElementById("summaryModelName"),
    summaryFeatureSchema: document.getElementById("summaryFeatureSchema"),
    summaryR2: document.getElementById("summaryR2"),
    summaryMAE: document.getElementById("summaryMAE"),
    downloadResultCsvBtn: document.getElementById("downloadResultCsvBtn"),
    printResultBtn: document.getElementById("printResultBtn"),
    predictAnotherBtn: document.getElementById("predictAnotherBtn"),
    downloadPdfBtn: document.getElementById("downloadPdfBtn"),
    modalDownloadPdfBtn: document.getElementById("modalDownloadPdfBtn"),
    resValGrade: document.getElementById("resValGrade"),
    resEvidenceTier: document.getElementById("resEvidenceTier"),
    resConfidenceScore: document.getElementById("resConfidenceScore"),
    resHierarchy: document.getElementById("resHierarchy"),
    resDataSource: document.getElementById("resDataSource"),
    resVarianceExplained: document.getElementById("resVarianceExplained"),
    resRmseMargin: document.getElementById("resRmseMargin"),
    resRmseBadge: document.getElementById("resRmseBadge"),
    resUnmodeledChips: document.getElementById("resUnmodeledChips"),
    resAppraisalDisclaimer: document.getElementById("resAppraisalDisclaimer"),
    localityExplorerSelect: document.getElementById("localityExplorerSelect"),
    applyLocalityToPredictorBtn: document.getElementById("applyLocalityToPredictorBtn"),
    locBenchName: document.getElementById("locBenchName"),
    locBenchCity: document.getElementById("locBenchCity"),
    locBenchAvgPPS: document.getElementById("locBenchAvgPPS"),
    locBench3BhkPrice: document.getElementById("locBench3BhkPrice"),
    locBench2BhkPrice: document.getElementById("locBench2BhkPrice"),
    locBench4BhkPrice: document.getElementById("locBench4BhkPrice"),
    locBenchRentalYield: document.getElementById("locBenchRentalYield"),
    locBenchSentiment: document.getElementById("locBenchSentiment"),
    metroChipsGrid: document.getElementById("metroChipsGrid"),
    viewReportBtn: document.getElementById("viewReportBtn"),
    compareLocationsBtn: document.getElementById("compareLocationsBtn"),
    resultValuationDate: document.getElementById("resultValuationDate"),

    // Location Comparison Modal
    compareLocationsModal: document.getElementById("compareLocationsModal"),
    closeCompareModalBtn: document.getElementById("closeCompareModalBtn"),
    closeCompareModalBtn2: document.getElementById("closeCompareModalBtn2"),
    compareSpecsText: document.getElementById("compareSpecsText"),
    compareLocationInput: document.getElementById("compareLocationInput"),
    addCompareLocBtn: document.getElementById("addCompareLocBtn"),
    compareLocChipsList: document.getElementById("compareLocChipsList"),
    comparisonTableBody: document.getElementById("comparisonTableBody"),
    exportCompareCsvBtn: document.getElementById("exportCompareCsvBtn"),

    // Detailed Valuation Report Modal
    valuationReportModal: document.getElementById("valuationReportModal"),
    closeReportModalBtn: document.getElementById("closeReportModalBtn"),
    closeReportModalBtn2: document.getElementById("closeReportModalBtn2"),
    printValuationReportBtn: document.getElementById("printValuationReportBtn"),
    reportDocDate: document.getElementById("reportDocDate"),
    repLoc: document.getElementById("repLoc"),
    repTier: document.getElementById("repTier"),
    repSqft: document.getElementById("repSqft"),
    repBhk: document.getElementById("repBhk"),
    repBath: document.getElementById("repBath"),
    repCoords: document.getElementById("repCoords"),
    repPriceLakhs: document.getElementById("repPriceLakhs"),
    repPriceRupees: document.getElementById("repPriceRupees"),
    repPriceSqft: document.getElementById("repPriceSqft"),
    repConfidence: document.getElementById("repConfidence"),


    // Market Insights Controls
    bhkFilterGroup: document.getElementById("bhkFilterGroup"),
    topLocSortGroup: document.getElementById("topLocSortGroup"),

    // History
    historyTableBody: document.getElementById("historyTableBody"),
    historyEmptyState: document.getElementById("historyEmptyState"),
    historyLoading: document.getElementById("historyLoading"),
    historySearchInput: document.getElementById("historySearchInput"),
    historyLocalitySelect: document.getElementById("historyLocalitySelect"),
    historyDateSelect: document.getElementById("historyDateSelect"),
    historySortSelect: document.getElementById("historySortSelect"),
    historyRecordCount: document.getElementById("historyRecordCount"),
    historyPagination: document.getElementById("historyPagination"),
    prevPageBtn: document.getElementById("prevPageBtn"),
    nextPageBtn: document.getElementById("nextPageBtn"),
    pageInfoText: document.getElementById("pageInfoText"),
    sortableHeaders: document.querySelectorAll(".sortable-th"),
    exportHistoryBtn: document.getElementById("exportHistoryBtn"),
    clearHistoryBtn: document.getElementById("clearHistoryBtn"),
    refreshHistoryBtn: document.getElementById("refreshHistoryBtn"),

    // Modals
    confirmModal: document.getElementById("confirmModal"),
    confirmTitle: document.getElementById("confirmTitle"),
    confirmMessage: document.getElementById("confirmMessage"),
    cancelModalBtn: document.getElementById("cancelModalBtn"),
    acceptModalBtn: document.getElementById("acceptModalBtn"),
    detailsModal: document.getElementById("detailsModal"),
    detailsBody: document.getElementById("detailsBody"),
    detailsTimestamp: document.getElementById("detailsTimestamp"),
    closeDetailsBtn: document.getElementById("closeDetailsBtn"),
    closeDetailsBtn2: document.getElementById("closeDetailsBtn2"),
    printDetailsBtn: document.getElementById("printDetailsBtn"),

  };

  // =========================================================================
  // Theme Management
  // =========================================================================
  function applyTheme(theme) {
    state.theme = theme;
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("homevalue_theme", theme);
    updateChartTheme();
  }

  function toggleTheme() {
    const nextTheme = state.theme === "dark" ? "light" : "dark";
    applyTheme(nextTheme);
    showToast(`Switched to ${nextTheme} mode`, "info");
  }

  elements.themeToggle.addEventListener("click", toggleTheme);
  applyTheme(state.theme);

  // =========================================================================
  // Mobile Drawer Navigation
  // =========================================================================
  function openDrawer() {
    elements.mobileDrawer.classList.add("open");
    elements.drawerBackdrop.classList.add("open");
  }

  function closeDrawer() {
    elements.mobileDrawer.classList.remove("open");
    elements.drawerBackdrop.classList.remove("open");
  }

  elements.mobileMenuBtn.addEventListener("click", openDrawer);
  elements.closeDrawerBtn.addEventListener("click", closeDrawer);
  elements.drawerBackdrop.addEventListener("click", closeDrawer);

  document.querySelectorAll(".mobile-nav-link").forEach((link) => {
    link.addEventListener("click", () => {
      closeDrawer();
    });
  });

  // =========================================================================
  // Toast Notification System
  // =========================================================================
  function showToast(message, type = "info", duration = 3500) {
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;

    let iconName = "info";
    if (type === "success") iconName = "check-circle-2";
    if (type === "error") iconName = "alert-circle";

    toast.innerHTML = `
      <i data-lucide="${iconName}"></i>
      <span>${escapeHtml(message)}</span>
    `;

    elements.toastContainer.appendChild(toast);
    if (window.lucide) window.lucide.createIcons();

    setTimeout(() => {
      toast.style.opacity = "0";
      setTimeout(() => toast.remove(), 250);
    }, duration);
  }

  function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }


  // =========================================================================
  // Authentication & Session Management
  // =========================================================================

  function getAuthHeaders() {
    const headers = { "Content-Type": "application/json" };
    if (state.authToken) {
      headers["Authorization"] = `Bearer ${state.authToken}`;
    }
    return headers;
  }

  function setAuthToken(token) {
    state.authToken = token;
    if (token) {
      localStorage.setItem("homevalue_token", token);
    } else {
      localStorage.removeItem("homevalue_token");
    }
  }

  function showModalAuthAlert(msg, isSuccess = false) {
    if (!elements.modalAuthAlert) return;
    elements.modalAuthAlert.classList.remove("hidden");
    elements.modalAuthAlert.className = isSuccess ? "auth-alert auth-alert-success" : "auth-alert auth-alert-danger";
    if (elements.modalAuthAlertText) {
      elements.modalAuthAlertText.textContent = msg;
    }
  }

  function hideModalAuthAlert() {
    if (elements.modalAuthAlert) {
      elements.modalAuthAlert.classList.add("hidden");
    }
  }

  function openAuthModal(tab = "login") {
    hideModalAuthAlert();
    switchAuthTab(tab);
    if (elements.authModal) {
      elements.authModal.classList.remove("hidden");
    }
    if (tab === "login" && elements.modalLoginEmail) {
      setTimeout(() => elements.modalLoginEmail.focus(), 150);
    } else if (tab === "signup" && elements.modalSignupName) {
      setTimeout(() => elements.modalSignupName.focus(), 150);
    }
  }

  function closeAuthModal() {
    if (elements.authModal) {
      elements.authModal.classList.add("hidden");
    }
    hideModalAuthAlert();
  }

  function switchAuthTab(tab) {
    hideModalAuthAlert();
    const isLogin = tab === "login";
    if (elements.tabBtnLogin) elements.tabBtnLogin.classList.toggle("active", isLogin);
    if (elements.tabBtnSignup) elements.tabBtnSignup.classList.toggle("active", !isLogin);
    if (elements.modalLoginPanel) elements.modalLoginPanel.classList.toggle("hidden", !isLogin);
    if (elements.modalSignupPanel) elements.modalSignupPanel.classList.toggle("hidden", isLogin);
    const title = document.getElementById("authModalTitle");
    const sub = document.getElementById("authModalSubtitle");
    if (title) title.textContent = isLogin ? "Account Sign In" : "Create Free Account";
    if (sub) sub.textContent = isLogin ? "Access your saved property valuations and private audit trail" : "Save valuations, download certificates, and monitor micro-markets";
  }

  function updateAuthUI() {
    const isAuth = state.isAuthenticated && state.user;

    // 1. Navbar State
    if (elements.guestNavButtons) elements.guestNavButtons.classList.toggle("hidden", isAuth);
    if (elements.userProfileNav) elements.userProfileNav.classList.toggle("hidden", !isAuth);
    if (elements.navDashboardLink) elements.navDashboardLink.classList.toggle("hidden", !isAuth);
    if (elements.navHistoryLink) {
      elements.navHistoryLink.textContent = isAuth ? "My Predictions" : "History";
    }

    if (isAuth && state.user) {
      const u = state.user;
      const initials = u.full_name
        .split(" ")
        .map((n) => n[0])
        .join("")
        .toUpperCase()
        .slice(0, 2);

      if (elements.navUserInitials) elements.navUserInitials.textContent = initials || "U";
      if (elements.navUserName) elements.navUserName.textContent = u.full_name.split(" ")[0];
      if (elements.dropdownUserFullName) elements.dropdownUserFullName.textContent = u.full_name;
      if (elements.dropdownUserEmail) elements.dropdownUserEmail.textContent = u.email;

      // Predictor notice
      if (elements.guestNoticeBanner) elements.guestNoticeBanner.classList.add("hidden");
      if (elements.userNoticeBanner) elements.userNoticeBanner.classList.remove("hidden");
      if (elements.noticeUserName) elements.noticeUserName.textContent = u.full_name;

      // History section
      if (elements.historyGuestGate) elements.historyGuestGate.classList.add("hidden");
      if (elements.historyControlsBar) elements.historyControlsBar.classList.remove("hidden");
      if (elements.historyTablePanel) elements.historyTablePanel.classList.remove("hidden");

      // Dashboard section
      if (elements.dashboardSection) elements.dashboardSection.classList.remove("hidden");
      if (elements.dashAvatarInitials) elements.dashAvatarInitials.textContent = initials || "U";
      if (elements.dashUserGreeting) elements.dashUserGreeting.textContent = `Welcome back, ${u.full_name}`;
      if (elements.dashUserEmail) elements.dashUserEmail.textContent = u.email;
    } else {
      // Guest state
      if (elements.guestNoticeBanner) elements.guestNoticeBanner.classList.remove("hidden");
      if (elements.userNoticeBanner) elements.userNoticeBanner.classList.add("hidden");

      // History section (locked gate)
      if (elements.historyGuestGate) elements.historyGuestGate.classList.remove("hidden");
      if (elements.historyControlsBar) elements.historyControlsBar.classList.add("hidden");
      if (elements.historyTablePanel) elements.historyTablePanel.classList.add("hidden");

      // Dashboard section
      if (elements.dashboardSection) elements.dashboardSection.classList.add("hidden");
    }

    if (window.lucide) window.lucide.createIcons();
  }

  async function checkAuthStatus() {
    try {
      const res = await fetch("/api/auth/me", {
        headers: getAuthHeaders(),
      });
      const data = await res.json();
      if (data.authenticated && data.user) {
        state.user = data.user;
        state.isAuthenticated = true;
        updateAuthUI();
        loadDashboard();
        loadHistory(1);
        loadHistoryLocations();
      } else {
        state.user = null;
        state.isAuthenticated = false;
        updateAuthUI();
      }
    } catch (err) {
      console.warn("Could not check authentication status:", err);
      state.user = null;
      state.isAuthenticated = false;
      updateAuthUI();
    }
  }

  async function handleLoginSubmit(email, password, rememberMe) {
    if (elements.modalSubmitLoginBtn) elements.modalSubmitLoginBtn.disabled = true;
    if (elements.modalLoginSpinner) elements.modalLoginSpinner.classList.remove("hidden");
    if (elements.modalLoginIcon) elements.modalLoginIcon.classList.add("hidden");
    if (elements.modalLoginBtnText) elements.modalLoginBtnText.textContent = "Signing in...";

    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password, remember_me: rememberMe }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        showModalAuthAlert(data.error || "Invalid email or password.");
        return;
      }

      state.user = data.user;
      state.isAuthenticated = true;
      if (data.token) {
        setAuthToken(data.token);
      }
      localStorage.setItem("homevalue_user", JSON.stringify(data.user));

      updateAuthUI();
      showToast(`Welcome back, ${data.user.full_name}!`, "success");
      closeAuthModal();
      loadDashboard();
      loadHistory(1);
      loadHistoryLocations();
    } catch (err) {
      console.error("Login network error:", err);
      showModalAuthAlert("Network error: Unable to contact authentication service.");
    } finally {
      if (elements.modalSubmitLoginBtn) elements.modalSubmitLoginBtn.disabled = false;
      if (elements.modalLoginSpinner) elements.modalLoginSpinner.classList.add("hidden");
      if (elements.modalLoginIcon) elements.modalLoginIcon.classList.remove("hidden");
      if (elements.modalLoginBtnText) elements.modalLoginBtnText.textContent = "Sign In";
    }
  }

  async function handleSignupSubmit(fullName, email, password, confirmPassword) {
    if (elements.modalSubmitSignupBtn) elements.modalSubmitSignupBtn.disabled = true;
    if (elements.modalSignupSpinner) elements.modalSignupSpinner.classList.remove("hidden");
    if (elements.modalSignupIcon) elements.modalSignupIcon.classList.add("hidden");
    if (elements.modalSignupBtnText) elements.modalSignupBtnText.textContent = "Creating account...";

    try {
      const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          full_name: fullName,
          email: email,
          password: password,
          confirm_password: confirmPassword,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        const errMsg = (data.validation_errors && Object.values(data.validation_errors)[0]) || data.error || "Registration failed.";
        showModalAuthAlert(errMsg);
        return;
      }

      state.user = data.user;
      state.isAuthenticated = true;
      if (data.token) {
        setAuthToken(data.token);
      }
      localStorage.setItem("homevalue_user", JSON.stringify(data.user));

      updateAuthUI();
      showToast(`Welcome to HomeValue AI, ${data.user.full_name}!`, "success");
      closeAuthModal();
      loadDashboard();
      loadHistory(1);
      loadHistoryLocations();
    } catch (err) {
      console.error("Signup network error:", err);
      showModalAuthAlert("Network error: Unable to contact registration service.");
    } finally {
      if (elements.modalSubmitSignupBtn) elements.modalSubmitSignupBtn.disabled = false;
      if (elements.modalSignupSpinner) elements.modalSignupSpinner.classList.add("hidden");
      if (elements.modalSignupIcon) elements.modalSignupIcon.classList.remove("hidden");
      if (elements.modalSignupBtnText) elements.modalSignupBtnText.textContent = "Create Free Account";
    }
  }

  async function handleLogout() {
    try {
      await fetch("/api/auth/logout", {
        method: "POST",
        headers: getAuthHeaders(),
      });
    } catch (err) {
      console.warn("Logout request failed:", err);
    }
    state.user = null;
    state.isAuthenticated = false;
    setAuthToken(null);
    localStorage.removeItem("homevalue_user");
    updateAuthUI();
    showToast("Signed out successfully. You are now browsing as guest.", "info");

    // Close any open dropdowns
    if (elements.userDropdownMenu) {
      elements.userDropdownMenu.classList.add("hidden");
    }

    // If currently at #dashboard, jump back to hero overview
    if (window.location.hash === "#dashboard") {
      window.location.hash = "#hero";
    }
  }

  async function loadDashboard() {
    if (!state.isAuthenticated) return;
    try {
      const res = await fetch("/api/user/dashboard", {
        headers: getAuthHeaders(),
      });
      if (!res.ok) return;
      const data = await res.json();
      if (!data.success || !data.stats) return;

      const stats = data.stats;
      if (elements.dashTotalSaved) elements.dashTotalSaved.textContent = stats.total_predictions || 0;
      if (elements.dashMaxPrice) elements.dashMaxPrice.textContent = `₹${Number(stats.max_price_lakhs || 0).toFixed(2)} L`;
      if (elements.dashAvgPPS) elements.dashAvgPPS.textContent = `₹${Number(stats.avg_pps || 0).toLocaleString("en-IN")} / sq ft`;
      if (elements.dashTopLocation) elements.dashTopLocation.textContent = stats.top_location || "None yet";

      if (elements.dashRecentTableBody) {
        const recents = stats.recent_predictions || [];
        if (!recents.length) {
          elements.dashRecentTableBody.innerHTML = `
            <tr>
              <td colspan="6" style="text-align:center; padding:1.75rem; color:var(--text-muted);">
                <i data-lucide="sparkles" style="width:22px; height:22px; margin-bottom:0.4rem; display:block; margin-inline:auto; color:var(--accent-gold);"></i>
                No valuations saved yet. Generate your first property prediction above!
              </td>
            </tr>
          `;
          if (window.lucide) window.lucide.createIcons();
          return;
        }

        elements.dashRecentTableBody.innerHTML = recents
          .map((r) => {
            const d = new Date(r.timestamp).toLocaleDateString("en-IN", {
              day: "numeric",
              month: "short",
            });
            const propMode = r.property_type === "land" ? "Plot / Site" : `${r.bhk} BHK • ${r.bath} Bath`;
            return `
              <tr>
                <td><small>${d}</small></td>
                <td><strong>${escapeHtml(r.location)}</strong></td>
                <td><small>${Number(r.total_sqft).toLocaleString("en-IN")} sq ft • ${propMode}</small></td>
                <td><strong style="color:var(--accent-gold);">₹${Number(r.predicted_price_lakhs).toFixed(2)} L</strong></td>
                <td>₹${Number(r.price_per_sqft).toLocaleString("en-IN")}</td>
                <td>
                  <button type="button" class="btn btn-xs btn-gold dash-pdf-btn" data-id="${r.id}" data-location="${escapeHtml(r.location)}" title="Download Official PDF Certificate">
                    <i data-lucide="file-down"></i> PDF
                  </button>
                </td>
              </tr>
            `;
          })
          .join("");

        elements.dashRecentTableBody.querySelectorAll(".dash-pdf-btn").forEach((btn) => {
          btn.addEventListener("click", () => downloadHistoryPdf(btn.dataset.id, btn.dataset.location));
        });

        if (window.lucide) window.lucide.createIcons();
      }
    } catch (err) {
      console.warn("Could not load dashboard stats:", err);
    }
  }

  // Hook Modal Buttons & Listeners
  if (elements.navLoginBtn) elements.navLoginBtn.addEventListener("click", () => openAuthModal("login"));
  if (elements.navSignupBtn) elements.navSignupBtn.addEventListener("click", () => openAuthModal("signup"));
  if (elements.guestNoticeLoginLink) {
    elements.guestNoticeLoginLink.addEventListener("click", (e) => {
      e.preventDefault();
      openAuthModal("login");
    });
  }
  if (elements.guestNoticeSignupLink) {
    elements.guestNoticeSignupLink.addEventListener("click", (e) => {
      e.preventDefault();
      openAuthModal("signup");
    });
  }
  if (elements.gateLoginBtn) elements.gateLoginBtn.addEventListener("click", () => openAuthModal("login"));
  if (elements.gateSignupBtn) elements.gateSignupBtn.addEventListener("click", () => openAuthModal("signup"));

  if (elements.closeAuthModalBtn) elements.closeAuthModalBtn.addEventListener("click", closeAuthModal);
  if (elements.tabBtnLogin) elements.tabBtnLogin.addEventListener("click", () => switchAuthTab("login"));
  if (elements.tabBtnSignup) elements.tabBtnSignup.addEventListener("click", () => switchAuthTab("signup"));

  if (elements.modalToggleLoginPwdBtn && elements.modalLoginPassword) {
    elements.modalToggleLoginPwdBtn.addEventListener("click", () => {
      const isPwd = elements.modalLoginPassword.type === "password";
      elements.modalLoginPassword.type = isPwd ? "text" : "password";
      if (elements.modalLoginEyeIcon) {
        elements.modalLoginEyeIcon.setAttribute("data-lucide", isPwd ? "eye-off" : "eye");
        if (window.lucide) window.lucide.createIcons();
      }
    });
  }

  if (elements.modalToggleSignupPwdBtn && elements.modalSignupPassword) {
    elements.modalToggleSignupPwdBtn.addEventListener("click", () => {
      const isPwd = elements.modalSignupPassword.type === "password";
      elements.modalSignupPassword.type = isPwd ? "text" : "password";
      if (elements.modalSignupEyeIcon) {
        elements.modalSignupEyeIcon.setAttribute("data-lucide", isPwd ? "eye-off" : "eye");
        if (window.lucide) window.lucide.createIcons();
      }
    });
  }

  if (elements.modalForgotPwdLink) {
    elements.modalForgotPwdLink.addEventListener("click", async (e) => {
      e.preventDefault();
      const email = elements.modalLoginEmail ? elements.modalLoginEmail.value.trim() : "";
      if (!email) {
        showModalAuthAlert("Please enter your email address to receive password reset instructions.");
        if (elements.modalLoginEmail) elements.modalLoginEmail.focus();
        return;
      }
      try {
        const res = await fetch("/api/auth/forgot-password", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email }),
        });
        const d = await res.json();
        showModalAuthAlert(d.message || "Reset link dispatched.", true);
      } catch (err) {
        showModalAuthAlert("Failed to contact auth service.");
      }
    });
  }

  if (elements.modalLoginForm) {
    elements.modalLoginForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const email = elements.modalLoginEmail.value.trim();
      const password = elements.modalLoginPassword.value;
      const remember = elements.modalRememberMe ? elements.modalRememberMe.checked : false;
      if (!email || !password) {
        showModalAuthAlert("Please enter both email address and password.");
        return;
      }
      handleLoginSubmit(email, password, remember);
    });
  }

  if (elements.modalSignupForm) {
    elements.modalSignupForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const name = elements.modalSignupName.value.trim();
      const email = elements.modalSignupEmail.value.trim();
      const password = elements.modalSignupPassword.value;
      const confirm = elements.modalSignupConfirmPassword.value;

      if (!name || name.length < 2) {
        showModalAuthAlert("Please enter your full name (at least 2 characters).");
        return;
      }
      if (!email || !email.includes("@")) {
        showModalAuthAlert("Please enter a valid email address.");
        return;
      }
      if (!password || password.length < 6) {
        showModalAuthAlert("Password must be at least 6 characters long.");
        return;
      }
      if (password !== confirm) {
        showModalAuthAlert("Passwords do not match. Please ensure both passwords match.");
        return;
      }
      handleSignupSubmit(name, email, password, confirm);
    });
  }

  // User Dropdown Menu Toggles
  if (elements.userMenuBtn && elements.userDropdownMenu) {
    elements.userMenuBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      elements.userDropdownMenu.classList.toggle("hidden");
    });

    document.addEventListener("click", (e) => {
      if (!elements.userProfileNav || !elements.userProfileNav.contains(e.target)) {
        elements.userDropdownMenu.classList.add("hidden");
      }
    });
  }

  if (elements.dropdownLogoutBtn) elements.dropdownLogoutBtn.addEventListener("click", handleLogout);
  if (elements.dashLogoutBtn) elements.dashLogoutBtn.addEventListener("click", handleLogout);

  // =========================================================================
  // API Health Check
  // =========================================================================
  async function checkApiHealth() {
    try {
      const res = await fetch("/api/health");
      if (!res.ok) throw new Error("API returned non-200");
      const data = await res.json();
      if (data.model_loaded) {
        elements.statusLabel.textContent = `API Ready (${data.supported_locations_count} Localities)`;
        elements.systemStatus.classList.remove("offline");
      } else {
        elements.statusLabel.textContent = "Model Degraded";
      }
    } catch (err) {
      elements.statusLabel.textContent = "API Offline";
      elements.systemStatus.classList.add("offline");
      console.warn("API health check failed:", err);
    }
  }

  // =========================================================================
  // Locations Fetch & Searchable Autocomplete
  // =========================================================================
  let highlightedIndex = -1;

  async function loadLocations() {
    try {
      const res = await fetch("/api/locations");
      if (!res.ok) throw new Error("Could not fetch locations");
      const data = await res.json();
      state.locations = data.locations || [];
    } catch (err) {
      console.error("Failed to load locations:", err);
    }
  }

  function renderSuggestions(query) {
    const list = elements.locationSuggestions;
    list.innerHTML = "";
    highlightedIndex = -1;

    const trimmed = query.trim().toLowerCase();
    if (!trimmed) {
      list.classList.add("hidden");
      return;
    }

    const matches = state.locations.filter((loc) =>
      loc.toLowerCase().includes(trimmed)
    );

    if (matches.length === 0) {
      const item = document.createElement("div");
      item.className = "suggestion-item";
      item.innerHTML = `<i data-lucide="map-pin"></i> <span>Use &quot;<strong>${escapeHtml(query.trim())}</strong>&quot; (Pan-India Valuation)</span>`;
      item.addEventListener("click", () => {
        elements.locationInput.value = query.trim();
        list.classList.add("hidden");
        clearFieldError(elements.locationError, elements.locationInput);
      });
      list.appendChild(item);
    } else {
      matches.slice(0, 10).forEach((loc, idx) => {
        const item = document.createElement("div");
        item.className = "suggestion-item";
        item.dataset.index = idx;
        item.innerHTML = `<i data-lucide="map-pin"></i> <span>${escapeHtml(loc)}</span>`;
        item.addEventListener("click", () => {
          elements.locationInput.value = loc;
          list.classList.add("hidden");
          clearFieldError(elements.locationError, elements.locationInput);
        });
        list.appendChild(item);
      });
    }

    list.classList.remove("hidden");
    if (window.lucide) window.lucide.createIcons();
  }

  elements.locationInput.addEventListener("input", (e) => {
    clearFieldError(elements.locationError, elements.locationInput);
    renderSuggestions(e.target.value);
  });

  elements.locationInput.addEventListener("keydown", (e) => {
    const list = elements.locationSuggestions;
    const items = list.querySelectorAll(".suggestion-item");
    if (list.classList.contains("hidden") || items.length === 0) return;

    if (e.key === "ArrowDown") {
      e.preventDefault();
      highlightedIndex = (highlightedIndex + 1) % items.length;
      updateHighlight(items);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      highlightedIndex = (highlightedIndex - 1 + items.length) % items.length;
      updateHighlight(items);
    } else if (e.key === "Enter") {
      e.preventDefault();
      if (highlightedIndex >= 0 && items[highlightedIndex]) {
        items[highlightedIndex].click();
      }
    } else if (e.key === "Escape") {
      list.classList.add("hidden");
    }
  });

  function updateHighlight(items) {
    items.forEach((item, idx) => {
      item.classList.toggle("highlighted", idx === highlightedIndex);
    });
  }

  // Close suggestions dropdown when clicking outside
  document.addEventListener("click", (e) => {
    if (!elements.locationInput.contains(e.target) && !elements.locationSuggestions.contains(e.target)) {
      elements.locationSuggestions.classList.add("hidden");
    }
  });

  // =========================================================================
  // Chip Selectors, Synchronized Slider & Quick Presets
  // =========================================================================

  function applyPreset(preset, presetIndex = null) {
    if (!preset) return;

    elements.locationInput.value = preset.location;
    elements.sqftInput.value = preset.sqft;
    if (elements.sqftSlider) {
      elements.sqftSlider.value = preset.sqft;
    }
    elements.sqftLabel.textContent = `${preset.sqft.toLocaleString("en-IN")} sq ft`;
    elements.sqftChips.forEach((c) => c.classList.toggle("active", Number(c.dataset.sqft) === preset.sqft));

    // BHK
    elements.bhkInput.value = preset.bhk;
    elements.bhkChips.forEach((c) => c.classList.toggle("active", Number(c.dataset.val) === preset.bhk));

    // Bath
    elements.bathInput.value = preset.bath;
    elements.bathChips.forEach((c) => c.classList.toggle("active", Number(c.dataset.val) === preset.bath));

    // Update preset pills active state
    if (elements.presetPills && elements.presetPills.length > 0) {
      elements.presetPills.forEach((pill, idx) => {
        pill.classList.toggle("active", idx === presetIndex);
      });
    }

    // Settlement tier preset or reset to auto
    const tier = preset.settlement_type || "auto";
    if (elements.settlementTypeInput) {
      elements.settlementTypeInput.value = tier;
    }
    if (elements.formSettlementModeLabel) {
      const labels = {
        auto: "Auto-Detect",
        city: "City",
        district: "District",
        village: "Village",
      };
      elements.formSettlementModeLabel.textContent = labels[tier] || "Auto-Detect";
    }
    if (elements.settlementPills && elements.settlementPills.length > 0) {
      elements.settlementPills.forEach((p) => p.classList.toggle("active", p.dataset.type === tier));
    }

    clearAllErrors();
    showToast(`Loaded preset: ${preset.location} (${preset.bhk} BHK, ${preset.sqft} sq ft)`, "info");
  }

  // Quick Preset Pills Click Listeners
  if (elements.presetPills && elements.presetPills.length > 0) {
    elements.presetPills.forEach((pill) => {
      pill.addEventListener("click", () => {
        const idx = parseInt(pill.dataset.preset, 10);
        if (!isNaN(idx) && state.samplePresets[idx]) {
          state.activeSampleIndex = (idx + 1) % state.samplePresets.length;
          applyPreset(state.samplePresets[idx], idx);
        }
      });
    });
  }

  // Settlement Tier Selector Click Listeners
  if (elements.settlementPills && elements.settlementPills.length > 0) {
    elements.settlementPills.forEach((pill) => {
      pill.addEventListener("click", () => {
        elements.settlementPills.forEach((p) => p.classList.remove("active"));
        pill.classList.add("active");
        const tierType = pill.dataset.type || "auto";
        if (elements.settlementTypeInput) {
          elements.settlementTypeInput.value = tierType;
        }
        if (elements.formSettlementModeLabel) {
          const labels = {
            auto: "Auto-Detect",
            city: "City",
            district: "District",
            village: "Village",
          };
          elements.formSettlementModeLabel.textContent = labels[tierType] || "Auto-Detect";
        }
      });
    });
  }

  // Synchronized Area Range Slider
  if (elements.sqftSlider) {
    elements.sqftSlider.addEventListener("input", (e) => {
      const val = e.target.value;
      elements.sqftInput.value = val;
      elements.sqftLabel.textContent = `${Number(val).toLocaleString("en-IN")} sq ft`;
      elements.sqftChips.forEach((c) => {
        c.classList.toggle("active", c.dataset.sqft === val);
      });
      updateLandUnitEquivalents(val);
      clearFieldError(elements.sqftError, elements.sqftInput);
    });
  }

  // Sq Ft Quick Chips
  elements.sqftChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      elements.sqftChips.forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      const val = chip.dataset.sqft;
      elements.sqftInput.value = val;
      if (elements.sqftSlider) {
        elements.sqftSlider.value = val;
      }
      elements.sqftLabel.textContent = `${Number(val).toLocaleString("en-IN")} sq ft`;
      updateLandUnitEquivalents(val);
      clearFieldError(elements.sqftError, elements.sqftInput);
    });
  });

  // Sq Ft Numeric Input
  elements.sqftInput.addEventListener("input", (e) => {
    const val = e.target.value;
    if (val && !isNaN(val)) {
      elements.sqftLabel.textContent = `${Number(val).toLocaleString("en-IN")} sq ft`;
      const numVal = Number(val);
      if (elements.sqftSlider && numVal >= Number(elements.sqftSlider.min) && numVal <= Number(elements.sqftSlider.max)) {
        elements.sqftSlider.value = numVal;
      }
      updateLandUnitEquivalents(numVal);
    }
    elements.sqftChips.forEach((c) => {
      c.classList.toggle("active", c.dataset.sqft === val);
    });
    clearFieldError(elements.sqftError, elements.sqftInput);
  });

  // Valuation Mode Switcher (Land + House vs Land / Site)
  function setValuationMode(mode) {
    if (elements.valuationModeInput) {
      elements.valuationModeInput.value = mode;
    }
    const isLand = mode === "land";

    if (elements.modeTabHouse) elements.modeTabHouse.classList.toggle("active", !isLand);
    if (elements.modeTabLand) elements.modeTabLand.classList.toggle("active", isLand);

    if (elements.houseBhkBathSection) {
      elements.houseBhkBathSection.classList.toggle("hidden", isLand);
    }
    if (elements.landSpecSection) {
      elements.landSpecSection.classList.toggle("hidden", !isLand);
    }

    if (elements.predictBtnText) {
      elements.predictBtnText.textContent = isLand ? "Generate Site Price Prediction" : "Generate House Price Prediction";
    }

    if (isLand && elements.sqftInput) {
      updateLandUnitEquivalents(elements.sqftInput.value);
    }
    clearAllErrors();
  }

  function updateLandUnitEquivalents(sqft) {
    const s = parseFloat(sqft) || 0;
    if (elements.landUnitSqYards) {
      elements.landUnitSqYards.textContent = `${(s / 9).toFixed(2)} Sq Yards (Gaj)`;
    }
    if (elements.landUnitCents) {
      elements.landUnitCents.textContent = `${(s / 435.6).toFixed(2)} Cents`;
    }
    if (elements.landUnitGunthas) {
      elements.landUnitGunthas.textContent = `${(s / 1089).toFixed(2)} Gunthas`;
    }
    if (elements.landUnitAcres) {
      elements.landUnitAcres.textContent = `${(s / 43560).toFixed(3)} Acres`;
    }
  }

  if (elements.modeTabHouse) {
    elements.modeTabHouse.addEventListener("click", () => setValuationMode("house"));
  }
  if (elements.modeTabLand) {
    elements.modeTabLand.addEventListener("click", () => setValuationMode("land"));
  }

  // BHK Chips
  elements.bhkChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      elements.bhkChips.forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      elements.bhkInput.value = chip.dataset.val;
      clearFieldError(elements.bhkError);
    });
  });

  // Bath Chips
  elements.bathChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      elements.bathChips.forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      elements.bathInput.value = chip.dataset.val;
      clearFieldError(elements.bathError);
    });
  });

  // Sample Data Button (Cycles through presets)
  elements.sampleDataBtn.addEventListener("click", () => {
    const curIdx = state.activeSampleIndex;
    const preset = state.samplePresets[curIdx];
    state.activeSampleIndex = (state.activeSampleIndex + 1) % state.samplePresets.length;
    applyPreset(preset, curIdx);
  });

  // Reset Button
  elements.resetFormBtn.addEventListener("click", () => {
    elements.locationInput.value = "";
    elements.sqftInput.value = "1500";
    if (elements.sqftSlider) {
      elements.sqftSlider.value = "1500";
    }
    elements.sqftLabel.textContent = "1,500 sq ft";
    elements.sqftChips.forEach((c) => c.classList.toggle("active", c.dataset.sqft === "1500"));

    elements.bhkInput.value = "3";
    elements.bhkChips.forEach((c) => c.classList.toggle("active", c.dataset.val === "3"));

    elements.bathInput.value = "2";
    elements.bathChips.forEach((c) => c.classList.toggle("active", c.dataset.val === "2"));

    if (elements.presetPills) {
      elements.presetPills.forEach((p) => p.classList.remove("active"));
    }

    if (elements.settlementTypeInput) {
      elements.settlementTypeInput.value = "auto";
    }
    if (elements.formSettlementModeLabel) {
      elements.formSettlementModeLabel.textContent = "Auto-Detect";
    }
    if (elements.settlementPills) {
      elements.settlementPills.forEach((p) => p.classList.toggle("active", p.dataset.type === "auto"));
    }

    clearAllErrors();
    showToast("Form reset to default parameters", "info");
  });

  function clearFieldError(errorEl, inputEl) {
    if (errorEl) {
      errorEl.classList.add("hidden");
      errorEl.textContent = "";
    }
    if (inputEl) {
      inputEl.classList.remove("is-invalid");
    }
  }

  function setFieldError(errorEl, inputEl, message) {
    if (errorEl) {
      errorEl.classList.remove("hidden");
      errorEl.textContent = message;
    }
    if (inputEl) {
      inputEl.classList.add("is-invalid");
    }
  }

  function clearAllErrors() {
    clearFieldError(elements.locationError, elements.locationInput);
    clearFieldError(elements.sqftError, elements.sqftInput);
    clearFieldError(elements.bhkError);
    clearFieldError(elements.bathError);
  }

  // Client Validation
  function validateForm() {
    clearAllErrors();
    let isValid = true;
    const isLand = elements.valuationModeInput && elements.valuationModeInput.value === "land";

    // Location
    const loc = elements.locationInput.value.trim();
    if (!loc) {
      setFieldError(elements.locationError, elements.locationInput, "Please enter or select an Indian city or locality.");
      isValid = false;
    }

    // Sq Ft
    const sqft = parseFloat(elements.sqftInput.value);
    if (isNaN(sqft) || sqft < 150 || sqft > 50000) {
      setFieldError(elements.sqftError, elements.sqftInput, "Total area must be between 150 and 50,000 sq ft.");
      isValid = false;
    }

    // Only validate BHK and Bath if NOT land/site mode
    if (!isLand) {
      // BHK
      const bhk = parseInt(elements.bhkInput.value, 10);
      if (isNaN(bhk) || bhk < 1 || bhk > 16) {
        setFieldError(elements.bhkError, null, "Please select a valid bedroom count (1-16).");
        isValid = false;
      }

      // Bath
      const bath = parseInt(elements.bathInput.value, 10);
      if (isNaN(bath) || bath < 1 || bath > 16) {
        setFieldError(elements.bathError, null, "Please select a valid bathroom count (1-16).");
        isValid = false;
      }

      // Habitable ratio check
      if (sqft && bhk && sqft / bhk < 150) {
        setFieldError(
          elements.sqftError,
          elements.sqftInput,
          `Selected area (${sqft} sq ft) is unrealistically small for ${bhk} BHK. Minimum realistic is 150 sq ft/bedroom.`
        );
        isValid = false;
      }
    }

    return isValid;
  }

  // =========================================================================
  // Prediction Submission & Rendering
  // =========================================================================
  elements.predictionForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    if (!validateForm()) {
      showToast("Please fix the highlighted input errors.", "error");
      return;
    }

    const isLand = elements.valuationModeInput && elements.valuationModeInput.value === "land";
    const payload = {
      location: elements.locationInput.value.trim(),
      total_sqft: parseFloat(elements.sqftInput.value),
      bhk: isLand ? 0 : parseInt(elements.bhkInput.value, 10),
      bath: isLand ? 0 : parseInt(elements.bathInput.value, 10),
      settlement_type: elements.settlementTypeInput ? elements.settlementTypeInput.value : "auto",
      property_mode: isLand ? "land" : "house",
    };

    // UI Loading state
    elements.submitPredictBtn.disabled = true;
    elements.predictSpinner.classList.remove("hidden");
    elements.predictBtnIcon.classList.add("hidden");
    elements.predictBtnText.textContent = isLand ? "Computing Site Price Prediction..." : "Computing House Price Prediction...";
    elements.predictStatusMsg.classList.remove("hidden");

    // Show skeleton loader
    if (elements.resultSkeleton) {
      elements.resultSkeleton.classList.remove("hidden");
    }
    elements.resultEmptyState.classList.add("hidden");
    elements.resultActiveState.classList.add("hidden");

    try {
      const response = await fetch("/api/predict", {
        method: "POST",
        headers: getAuthHeaders(),
        body: JSON.stringify(payload),
      });

      const data = await response.json();

      if (!response.ok) {
        if (data.validation_errors) {
          if (data.validation_errors.location) {
            setFieldError(elements.locationError, elements.locationInput, data.validation_errors.location);
          }
          if (data.validation_errors.total_sqft) {
            setFieldError(elements.sqftError, elements.sqftInput, data.validation_errors.total_sqft);
          }
          if (data.validation_errors.bhk) {
            setFieldError(elements.bhkError, null, data.validation_errors.bhk);
          }
          if (data.validation_errors.bath) {
            setFieldError(elements.bathError, null, data.validation_errors.bath);
          }
          showToast("Validation failed. Please review the highlighted fields.", "error");
        } else {
          showToast(data.error || "Prediction request failed.", "error");
        }
        return;
      }

      // Success: render result card
      state.currentPrediction = data;
      renderResultCard(data);

      if (data.is_guest) {
        showToast(isLand ? "Site valuation computed (Guest Mode)" : "House valuation computed (Guest Mode)", "info");
      } else {
        showToast(isLand ? "Site valuation saved to your account!" : "House valuation saved to your account!", "success");
      }

      // Refresh prediction history and dashboard if authenticated
      if (state.isAuthenticated) {
        loadHistory(1);
        loadHistoryLocations();
        loadDashboard();
      }
    } catch (err) {
      console.error("Prediction network error:", err);
      showToast("Network error: Unable to contact prediction server.", "error");
    } finally {
      elements.submitPredictBtn.disabled = false;
      elements.predictSpinner.classList.add("hidden");
      elements.predictBtnIcon.classList.remove("hidden");
      const currentIsLand = elements.valuationModeInput && elements.valuationModeInput.value === "land";
      elements.predictBtnText.textContent = currentIsLand ? "Generate Site Price Prediction" : "Generate House Price Prediction";
      elements.predictStatusMsg.classList.add("hidden");
      if (elements.resultSkeleton) {
        elements.resultSkeleton.classList.add("hidden");
      }
      if (!state.currentPrediction) {
        elements.resultEmptyState.classList.remove("hidden");
      }
    }
  });

  function renderResultCard(data) {
    const { prediction, property_details, model_metadata } = data;

    elements.resultPriceLakhs.textContent = prediction.price_lakhs.toFixed(2);
    elements.resultPriceRupees.textContent = `Approx. ${prediction.formatted_rupees}`;
    elements.resultPricePerSqft.textContent = prediction.formatted_price_per_sqft;

    // Render Land / Site Multi-Unit Metrics if available
    if (prediction.land_metrics && elements.landResultMetrics) {
      elements.landResultMetrics.classList.remove("hidden");
      const lm = prediction.land_metrics;
      if (elements.landRateSqYard) elements.landRateSqYard.textContent = lm.formatted_rate_per_sqyard;
      if (elements.landRateCent) elements.landRateCent.textContent = lm.formatted_rate_per_cent;
      if (elements.landRateGuntha) elements.landRateGuntha.textContent = lm.formatted_rate_per_guntha;
      if (elements.landRateAcre) elements.landRateAcre.textContent = lm.formatted_rate_per_acre;
      elements.summaryBhk.textContent = "Plot / Land";
      elements.summaryBath.textContent = `${lm.area_sqyard} Sq Yards`;
    } else if (elements.landResultMetrics) {
      elements.landResultMetrics.classList.add("hidden");
      elements.summaryBhk.textContent = `${property_details.bhk} BHK`;
      elements.summaryBath.textContent = `${property_details.bath} Bath`;
    }

    if (prediction.confidence_range) {
      elements.confidenceRange.textContent = `${prediction.confidence_range.formatted_range} (${prediction.confidence_range.formatted_rupees_range})`;
      if (elements.confidenceLevel && prediction.confidence_range.confidence_level) {
        elements.confidenceLevel.textContent = prediction.confidence_range.confidence_level;
      }
      if (elements.confidenceBar) {
        elements.confidenceBar.style.width = "75%";
      }
    }

    // Geocoding and Location Coordinates
    const coords = data.coordinates || {};
    const lat = coords.latitude !== undefined ? coords.latitude : coords.lat;
    const lng = coords.longitude !== undefined ? coords.longitude : coords.lng;
    const resolvedLoc = coords.resolved_locality || property_details.resolved_locality || property_details.city;
    const resolvedAddr = coords.resolved_address || property_details.resolved_address || property_details.location;

    if (elements.summaryAddress) {
      elements.summaryAddress.textContent = resolvedAddr;
    }
    if (elements.summaryCoords) {
      if (lat !== undefined && lng !== undefined && lat !== null && lng !== null) {
        const latDir = lat >= 0 ? "N" : "S";
        const lngDir = lng >= 0 ? "E" : "W";
        elements.summaryCoords.textContent = `${Math.abs(lat).toFixed(4)}° ${latDir}, ${Math.abs(lng).toFixed(4)}° ${lngDir} • Locality: ${resolvedLoc}`;
      } else {
        elements.summaryCoords.textContent = `Locality: ${resolvedLoc}`;
      }
    }

    elements.summaryLocation.textContent = resolvedLoc || property_details.location;
    if (elements.summarySpecCoords) {
      if (lat !== undefined && lng !== undefined && lat !== null && lng !== null) {
        elements.summarySpecCoords.textContent = `${lat.toFixed(4)}°, ${lng.toFixed(4)}°`;
      } else {
        elements.summarySpecCoords.textContent = "--";
      }
    }
    elements.summarySqft.textContent = `${Number(property_details.total_sqft).toLocaleString("en-IN")} sq ft`;
    if (!prediction.land_metrics) {
      elements.summaryBhk.textContent = `${property_details.bhk} BHK`;
      elements.summaryBath.textContent = `${property_details.bath} Bath`;
    }

    // Render Professional Data Availability & Calibration Grade
    if (data.data_availability) {
      const da = data.data_availability;
      if (elements.resValGrade) elements.resValGrade.textContent = da.valuation_grade || "Grade A • Direct Match";
      if (elements.resEvidenceTier) elements.resEvidenceTier.textContent = da.evidence_tier || "Tier 1 — Direct Locality Model Match";
      if (elements.resConfidenceScore) elements.resConfidenceScore.textContent = da.confidence_score || "88% (High Confidence)";
      if (elements.resHierarchy) elements.resHierarchy.textContent = da.settlement_hierarchy || "City / Metro Core";
      if (elements.resDataSource) elements.resDataSource.textContent = da.data_source || "10,228 Historical Sales & National Postal Gazetteer";
    }

    // Render Transparent Limitations & Model Variance
    if (data.transparent_limitations) {
      const tl = data.transparent_limitations;
      if (elements.resVarianceExplained) elements.resVarianceExplained.textContent = tl.variance_explained || "77.42%";
      if (elements.resRmseMargin) elements.resRmseMargin.textContent = tl.error_band_rmse || "±₹33.40 Lakhs";
      if (elements.resRmseBadge) elements.resRmseBadge.textContent = `RMSE: ${tl.error_band_rmse || '±₹33.40L'}`;
      if (elements.resAppraisalDisclaimer && tl.appraisal_disclaimer) {
        elements.resAppraisalDisclaimer.textContent = tl.appraisal_disclaimer;
      }
      if (elements.resUnmodeledChips && Array.isArray(tl.unmodeled_factors)) {
        elements.resUnmodeledChips.innerHTML = tl.unmodeled_factors
          .map(factor => `<span class="unmodeled-chip">${escapeHtml(factor)}</span>`)
          .join("");
      }
    }

    elements.summaryModelName.textContent = model_metadata.name;
    if (elements.summaryFeatureSchema) {
      const schema = (model_metadata && model_metadata.feature_schema) || ["location", "total_sqft", "bath", "bhk"];
      elements.summaryFeatureSchema.textContent = schema.join(", ");
    }
    const r2Val = model_metadata.test_r2_score !== undefined ? model_metadata.test_r2_score : model_metadata.r2_score;
    elements.summaryR2.textContent = `${(r2Val * 100).toFixed(2)}%`;
    elements.summaryMAE.textContent = `₹${model_metadata.mae_lakhs.toFixed(2)}L`;

    // Dynamic Valuation Date & Timestamp
    const now = new Date();
    const formattedDate = now.toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });
    const formattedTime = now.toLocaleTimeString("en-IN", {
      hour: "2-digit",
      minute: "2-digit",
    });
    const tsEl = document.getElementById("resultTimestamp");
    if (tsEl) {
      tsEl.textContent = `${formattedDate} • ${formattedTime}`;
    }
    if (elements.resultValuationDate) {
      elements.resultValuationDate.textContent = `Valuation Date: ${formattedDate}`;
    }

    // Swap empty & skeleton states with active result
    elements.resultEmptyState.classList.add("hidden");
    if (elements.resultSkeleton) {
      elements.resultSkeleton.classList.add("hidden");
    }
    elements.resultActiveState.classList.remove("hidden");

    if (window.lucide) window.lucide.createIcons();
  }

  // Result card actions
  if (elements.downloadResultCsvBtn) {
    elements.downloadResultCsvBtn.addEventListener("click", () => {
    if (!state.currentPrediction) return;
    const p = state.currentPrediction;
    let csvContent =
      "data:text/csv;charset=utf-8," +
      "Metric,Value\n" +
      `Locality,"${p.property_details.location}"\n` +
      `Settlement Tier,"${p.settlement_analysis ? p.settlement_analysis.pricing_level.toUpperCase() : 'N/A'}"\n` +
      `Area Sq Ft,${p.property_details.total_sqft}\n` +
      `Bedrooms BHK,${p.property_details.bhk}\n` +
      `Bathrooms,${p.property_details.bath}\n` +
      `Estimated Price Lakhs,${p.prediction.price_lakhs}\n` +
      `Estimated Price INR,${p.prediction.price_rupees}\n` +
      `Price Per Sq Ft,${p.prediction.price_per_sqft}\n` +
      `Model Name,"${p.model_metadata.name}"\n` +
      `Test R2 Score,${p.model_metadata.r2_score}\n`;

    if (p.settlement_analysis && p.settlement_analysis.comparison) {
      const c = p.settlement_analysis.comparison;
      csvContent += `City Tier Estimate,"${c.city.formatted_lakhs} (${c.city.formatted_price_per_sqft})"\n`;
      csvContent += `District Tier Estimate,"${c.district.formatted_lakhs} (${c.district.formatted_price_per_sqft})"\n`;
      csvContent += `Village Tier Estimate,"${c.village.formatted_lakhs} (${c.village.formatted_price_per_sqft})"\n`;
    }

    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `valuation_${p.property_details.location.replace(/\s+/g, "_")}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    showToast("Downloaded valuation CSV", "success");
    });
  }

  if (elements.printResultBtn) {
    elements.printResultBtn.addEventListener("click", () => {
      window.print();
    });
  }

  if (elements.predictAnotherBtn) {
    elements.predictAnotherBtn.addEventListener("click", () => {
      elements.locationInput.focus();
      elements.locationInput.select();
      showToast("Ready for next property valuation", "info");
    });
  }

  // =========================================================================
  // Professional PDF Valuation Certificate Download Controller
  // =========================================================================
  async function downloadValuationPdf(predictionData) {
    if (!predictionData) {
      showToast("Please generate a valuation first to download the PDF report.", "warning");
      return;
    }
    showToast("Compiling official PDF Valuation Certificate...", "info");
    try {
      const res = await fetch("/api/predict/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(predictionData),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || `Server responded with HTTP ${res.status}`);
      }
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      const loc = (predictionData.property_details && predictionData.property_details.location) || "Property";
      a.href = url;
      a.download = `HomeValue_Valuation_Report_${loc.replace(/\s+/g, "_")}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
      showToast("PDF valuation certificate downloaded successfully!", "success");
    } catch (err) {
      console.error("PDF generation failed:", err);
      showToast(`PDF download failed: ${err.message}`, "error");
    }
  }

  if (elements.downloadPdfBtn) {
    elements.downloadPdfBtn.addEventListener("click", () => {
      downloadValuationPdf(state.currentPrediction);
    });
  }

  if (elements.modalDownloadPdfBtn) {
    elements.modalDownloadPdfBtn.addEventListener("click", () => {
      downloadValuationPdf(state.currentPrediction);
    });
  }

  // =========================================================================
  // Detailed Valuation Report Controller
  // =========================================================================
  if (elements.viewReportBtn) {
    elements.viewReportBtn.addEventListener("click", () => {
      if (!state.currentPrediction) {
        showToast("Please run a prediction first to generate a report.", "warning");
        return;
      }
      populateValuationReport(state.currentPrediction);
      elements.valuationReportModal.classList.remove("hidden");
    });
  }

  function populateValuationReport(data) {
    const { prediction, property_details, model_metadata, settlement_analysis } = data;
    const now = new Date();
    const formattedDate = now.toLocaleDateString("en-IN", {
      day: "numeric",
      month: "long",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });

    if (elements.reportDocDate) {
      elements.reportDocDate.textContent = `Valuation Date: ${formattedDate}`;
    }
    if (elements.repLoc) {
      elements.repLoc.textContent = property_details.resolved_locality || property_details.location;
    }
    if (elements.repTier) {
      const tier = settlement_analysis ? (settlement_analysis.tier_name || settlement_analysis.pricing_level) : "City";
      elements.repTier.textContent = tier;
    }
    if (elements.repSqft) {
      elements.repSqft.textContent = `${Number(property_details.total_sqft).toLocaleString("en-IN")} sq ft`;
    }
    if (elements.repBhk) {
      elements.repBhk.textContent = prediction.land_metrics ? "Vacant Site / Plot" : `${property_details.bhk} BHK`;
    }
    if (elements.repBath) {
      elements.repBath.textContent = prediction.land_metrics ? `${prediction.land_metrics.area_sqyard} Sq Yards` : `${property_details.bath} Bathrooms`;
    }
    if (elements.repCoords) {
      const coords = data.coordinates || {};
      const lat = coords.latitude !== undefined ? coords.latitude : coords.lat;
      const lng = coords.longitude !== undefined ? coords.longitude : coords.lng;
      if (lat !== undefined && lng !== undefined && lat !== null && lng !== null) {
        elements.repCoords.textContent = `${lat.toFixed(4)}°, ${lng.toFixed(4)}°`;
      } else {
        elements.repCoords.textContent = "Location Benchmark";
      }
    }
    if (elements.repPriceLakhs) {
      elements.repPriceLakhs.textContent = `${prediction.formatted_lakhs}`;
    }
    if (elements.repPriceRupees) {
      elements.repPriceRupees.textContent = `${prediction.formatted_rupees}`;
    }
    if (elements.repPriceSqft) {
      elements.repPriceSqft.textContent = `${prediction.formatted_price_per_sqft}`;
    }
    if (elements.repConfidence) {
      elements.repConfidence.textContent = prediction.confidence_range ? prediction.confidence_range.formatted_range : "±₹33.40L";
    }
  }

  if (elements.closeReportModalBtn) {
    elements.closeReportModalBtn.addEventListener("click", () => {
      elements.valuationReportModal.classList.add("hidden");
    });
  }
  if (elements.closeReportModalBtn2) {
    elements.closeReportModalBtn2.addEventListener("click", () => {
      elements.valuationReportModal.classList.add("hidden");
    });
  }
  if (elements.printValuationReportBtn) {
    elements.printValuationReportBtn.addEventListener("click", () => {
      window.print();
    });
  }

  // =========================================================================
  // Location Comparison Controller
  // =========================================================================
  const comparisonState = {
    locations: [],
    results: [],
  };

  if (elements.compareLocationsBtn) {
    elements.compareLocationsBtn.addEventListener("click", () => {
      if (!state.currentPrediction) {
        showToast("Please run a prediction first to compare locations.", "warning");
        return;
      }
      openComparisonModal();
    });
  }

  function openComparisonModal() {
    const p = state.currentPrediction;
    const baseLoc = p.property_details.location;
    comparisonState.locations = [baseLoc];
    const suggestions = ["Whitefield, Bengaluru", "Nellore, Andhra Pradesh", "Bandra West, Mumbai", "524226"];
    suggestions.forEach((s) => {
      if (!comparisonState.locations.includes(s) && comparisonState.locations.length < 4) {
        comparisonState.locations.push(s);
      }
    });

    const isLand = p.property_details.property_mode === "land";
    if (elements.compareSpecsText) {
      elements.compareSpecsText.textContent = isLand
        ? `${Number(p.property_details.total_sqft).toLocaleString("en-IN")} sq ft • Site / Plot Valuation`
        : `${Number(p.property_details.total_sqft).toLocaleString("en-IN")} sq ft • ${p.property_details.bhk} BHK • ${p.property_details.bath} Bath`;
    }

    renderCompareLocationChips();
    executeLocationComparison();
    elements.compareLocationsModal.classList.remove("hidden");
  }

  function renderCompareLocationChips() {
    if (!elements.compareLocChipsList) return;
    elements.compareLocChipsList.innerHTML = comparisonState.locations
      .map(
        (loc, idx) => `
        <span class="hero-quick-tag" style="display:inline-flex; align-items:center; gap:0.35rem;">
          ${loc} ${idx === 0 ? "<em>(Base)</em>" : ""}
          ${idx > 0 ? `<button type="button" onclick="window.removeCompareLoc(${idx})" style="background:none;border:none;color:inherit;cursor:pointer;padding:0 2px;font-size:1rem;line-height:1;">&times;</button>` : ""}
        </span>
      `
      )
      .join("");
  }

  window.removeCompareLoc = (index) => {
    if (index === 0 || index >= comparisonState.locations.length) return;
    comparisonState.locations.splice(index, 1);
    renderCompareLocationChips();
    executeLocationComparison();
  };

  if (elements.addCompareLocBtn) {
    elements.addCompareLocBtn.addEventListener("click", () => {
      const val = elements.compareLocationInput.value.trim();
      if (!val) return;
      if (comparisonState.locations.includes(val)) {
        showToast("Location is already in comparison list", "info");
        return;
      }
      if (comparisonState.locations.length >= 8) {
        showToast("Maximum 8 locations can be compared at once", "warning");
        return;
      }
      comparisonState.locations.push(val);
      elements.compareLocationInput.value = "";
      renderCompareLocationChips();
      executeLocationComparison();
    });
  }

  if (elements.compareLocationInput) {
    elements.compareLocationInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        elements.addCompareLocBtn.click();
      }
    });
  }

  async function executeLocationComparison() {
    if (!state.currentPrediction || comparisonState.locations.length < 2) return;
    const p = state.currentPrediction;
    elements.comparisonTableBody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:1.5rem; color:var(--accent-cyan);"><span class="pulse-dot" style="display:inline-block; margin-right:8px;"></span> Computing multi-location valuation models...</td></tr>`;

    try {
      const res = await fetch("/api/predict/compare", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          locations: comparisonState.locations,
          total_sqft: p.property_details.total_sqft,
          bhk: p.property_details.bhk,
          bath: p.property_details.bath,
          property_mode: p.property_details.property_mode,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        elements.comparisonTableBody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:1rem; color:var(--danger);">${data.error || "Failed to compare locations"}</td></tr>`;
        return;
      }

      comparisonState.results = data.comparisons;
      renderComparisonTable(data.comparisons);
    } catch (err) {
      console.error("Comparison error:", err);
      elements.comparisonTableBody.innerHTML = `<tr><td colspan="5" style="text-align:center; padding:1rem; color:var(--danger);">Network error fetching comparisons</td></tr>`;
    }
  }

  function renderComparisonTable(comparisons) {
    if (!elements.comparisonTableBody) return;
    elements.comparisonTableBody.innerHTML = comparisons
      .map((c) => {
        if (c.status === "error") {
          return `
            <tr>
              <td><strong>${c.location}</strong></td>
              <td colspan="4" style="color:var(--danger); font-size:0.8rem;">${c.error || "Estimation error"}</td>
            </tr>
          `;
        }

        let deltaHtml = "";
        if (c.is_base) {
          deltaHtml = `<span class="delta-badge base">Base Benchmark</span>`;
        } else if (c.difference_lakhs > 0) {
          deltaHtml = `<span class="delta-badge positive">+₹${c.difference_lakhs.toFixed(2)}L (+${c.difference_percent}%)</span>`;
        } else if (c.difference_lakhs < 0) {
          deltaHtml = `<span class="delta-badge negative">-₹${Math.abs(c.difference_lakhs).toFixed(2)}L (${c.difference_percent}%)</span>`;
        } else {
          deltaHtml = `<span class="delta-badge base">Identical</span>`;
        }

        const tierName = c.settlement_type ? c.settlement_type.charAt(0).toUpperCase() + c.settlement_type.slice(1) : "City";

        return `
          <tr class="${c.is_base ? 'base-row' : ''}">
            <td>
              <strong>${c.resolved_locality || c.location}</strong>
              ${c.city ? `<br><small style="color:var(--text-muted);">${c.city}, ${c.state}</small>` : ""}
            </td>
            <td><span class="badge-sm">${tierName}</span></td>
            <td><strong style="color:var(--text-primary);">${c.formatted_lakhs}</strong><br><small style="color:var(--text-secondary);">${c.formatted_rupees}</small></td>
            <td>${c.formatted_price_per_sqft}</td>
            <td>${deltaHtml}</td>
          </tr>
        `;
      })
      .join("");
  }

  if (elements.closeCompareModalBtn) {
    elements.closeCompareModalBtn.addEventListener("click", () => {
      elements.compareLocationsModal.classList.add("hidden");
    });
  }
  if (elements.closeCompareModalBtn2) {
    elements.closeCompareModalBtn2.addEventListener("click", () => {
      elements.compareLocationsModal.classList.add("hidden");
    });
  }

  if (elements.exportCompareCsvBtn) {
    elements.exportCompareCsvBtn.addEventListener("click", () => {
      if (!comparisonState.results || !comparisonState.results.length) {
        showToast("No comparison data available to export", "warning");
        return;
      }
      let csv = "data:text/csv;charset=utf-8,Location,Tier,Price Lakhs,Price INR,Price Per Sq Ft,Diff Lakhs,Diff Percent,Status\n";
      comparisonState.results.forEach((r) => {
        csv += `"${r.location}","${r.settlement_type || ''}",${r.price_lakhs || ''},${r.price_rupees || ''},${r.price_per_sqft || ''},${r.difference_lakhs || 0},${r.difference_percent || 0},"${r.status}"\n`;
      });
      const encodedUri = encodeURI(csv);
      const link = document.createElement("a");
      link.setAttribute("href", encodedUri);
      link.setAttribute("download", `locations_comparison_${Date.now()}.csv`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      showToast("Downloaded comparison CSV", "success");
    });
  }

  // =========================================================================
  // Hero Search Handlers
  // =========================================================================
  window.handleHeroSearch = () => {
    const heroInput = document.getElementById("heroLocationInput");
    if (!heroInput) return;
    const query = heroInput.value.trim();
    if (!query) {
      showToast("Please enter a location or PIN code in the search bar.", "info");
      heroInput.focus();
      return;
    }
    elements.locationInput.value = query;
    const predictSection = document.getElementById("predict");
    if (predictSection) {
      predictSection.scrollIntoView({ behavior: "smooth" });
    }
    setTimeout(() => {
      elements.submitPredictBtn.click();
    }, 450);
  };

  window.quickJumpLocation = (loc) => {
    const heroInput = document.getElementById("heroLocationInput");
    if (heroInput) heroInput.value = loc;
    elements.locationInput.value = loc;
    const predictSection = document.getElementById("predict");
    if (predictSection) {
      predictSection.scrollIntoView({ behavior: "smooth" });
    }
    setTimeout(() => {
      elements.submitPredictBtn.click();
    }, 450);
  };

  // =========================================================================
  // Market Insights & Chart.js Visualizations
  // =========================================================================

  function ensureChartJsLoaded() {
    if (typeof window.Chart !== "undefined") {
      return Promise.resolve(window.Chart);
    }
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "assets/chart.umd.min.js";
      script.onload = () => {
        if (typeof window.Chart !== "undefined") {
          resolve(window.Chart);
        } else {
          reject(new Error("Chart.js failed to initialize"));
        }
      };
      script.onerror = () => {
        const cdnScript = document.createElement("script");
        cdnScript.src = "https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js";
        cdnScript.onload = () => {
          if (typeof window.Chart !== "undefined") {
            resolve(window.Chart);
          } else {
            reject(new Error("Chart.js failed to initialize from CDN"));
          }
        };
        cdnScript.onerror = () => reject(new Error("Failed to load Chart.js library"));
        document.head.appendChild(cdnScript);
      };
      document.head.appendChild(script);
    });
  }

  function destroyChart(key) {
    if (state.charts[key]) {
      try {
        state.charts[key].destroy();
      } catch (err) {
        console.warn(`Error destroying chart ${key}:`, err);
      }
      state.charts[key] = null;
    }
  }

  function setChartOverlay(statusId, { loading = false, error = false, title = "", message = "" }) {
    const el = document.getElementById(statusId);
    if (!el) return;
    if (!loading && !error) {
      el.classList.add("hidden");
      el.innerHTML = "";
      return;
    }
    el.classList.remove("hidden");
    if (loading) {
      el.innerHTML = `
        <div class="spinner"></div>
        <div class="chart-empty-msg">
          <strong>${title || "Loading visualization..."}</strong>
          <span>${message || "Computing market dataset analytics"}</span>
        </div>
      `;
    } else {
      el.innerHTML = `
        <div class="chart-empty-msg">
          <i data-lucide="alert-circle" style="color:var(--danger); width:28px; height:28px; margin-bottom:0.25rem;"></i>
          <strong>${title || "Visualization Unavailable"}</strong>
          <span>${message || "No verified records available for this visualization."}</span>
        </div>
        <button type="button" class="btn btn-sm btn-secondary" onclick="window.retryLoadInsights()" style="margin-top:0.5rem;">
          <i data-lucide="refresh-cw"></i> Retry
        </button>
      `;
      if (window.lucide) window.lucide.createIcons();
    }
  }

  async function loadInsights() {
    ["statusPriceDist", "statusBhkDist", "statusTopLoc", "statusAreaPrice", "statusModelComp"].forEach((id) => {
      setChartOverlay(id, { loading: true, title: "Loading Chart", message: "Fetching market statistics..." });
    });

    try {
      await ensureChartJsLoaded();
      const res = await fetch("/api/insights");
      if (!res.ok) throw new Error(`Server returned HTTP ${res.status}`);
      const data = await res.json();
      if (!data.success || !data.insights) throw new Error("Invalid response format from insights API");

      state.insightsData = data.insights;
      updateKpis(data.insights.summary);
      setupLocalityExplorer(data.insights);
      setupMetroSpectrum(data.insights);
      initCharts(data.insights);

      ["statusPriceDist", "statusBhkDist", "statusTopLoc", "statusAreaPrice", "statusModelComp"].forEach((id) => {
        setChartOverlay(id, {});
      });
    } catch (err) {
      console.error("Failed to load insights:", err);
      ["statusPriceDist", "statusBhkDist", "statusTopLoc", "statusAreaPrice", "statusModelComp"].forEach((id) => {
        setChartOverlay(id, {
          error: true,
          title: "Chart Load Error",
          message: err.message || "Failed to contact market intelligence service.",
        });
      });
    }
  }

  window.retryLoadInsights = () => {
    loadInsights();
  };

  // =========================================================================
  // Locality Benchmark Explorer & Pan-India Metro Comparison Spectrum
  // =========================================================================
  function setupLocalityExplorer(insights) {
    if (!elements.localityExplorerSelect || !insights.locality_benchmarks) return;
    const benchmarks = insights.locality_benchmarks;
    const keys = Object.keys(benchmarks);
    if (!keys.length) return;

    elements.localityExplorerSelect.innerHTML = keys
      .map(k => `<option value="${escapeHtml(k)}">${escapeHtml(benchmarks[k].locality || k)} (${escapeHtml(benchmarks[k].city)})</option>`)
      .join("");

    function renderSelectedLocality(key) {
      const b = benchmarks[key];
      if (!b) return;
      if (elements.locBenchName) elements.locBenchName.textContent = b.locality || key;
      if (elements.locBenchCity) elements.locBenchCity.textContent = `${b.city}, ${b.state} • ${b.tier || 'Benchmark Corridor'}`;
      if (elements.locBenchAvgPPS) elements.locBenchAvgPPS.textContent = `₹${Number(b.avg_pps_rupees).toLocaleString("en-IN")}`;
      if (elements.locBench3BhkPrice) elements.locBench3BhkPrice.textContent = `₹${Number(b.bhk_3_price_lakhs || b.avg_price_lakhs).toFixed(2)} Lakhs`;
      if (elements.locBench2BhkPrice) elements.locBench2BhkPrice.textContent = `₹${Number(b.bhk_2_price_lakhs || (b.avg_price_lakhs * 0.65)).toFixed(2)} Lakhs`;
      if (elements.locBench4BhkPrice) elements.locBench4BhkPrice.textContent = `₹${Number(b.bhk_4_price_lakhs || (b.avg_price_lakhs * 1.85)).toFixed(2)} Lakhs`;
      if (elements.locBenchRentalYield) elements.locBenchRentalYield.textContent = b.rental_yield || "3.5% Gross";
      if (elements.locBenchSentiment) elements.locBenchSentiment.textContent = b.price_growth_sentiment || "Stable Residential Demand";
    }

    elements.localityExplorerSelect.addEventListener("change", (e) => {
      renderSelectedLocality(e.target.value);
    });

    // Default to Whitefield or first item
    const defaultKey = keys.includes("Whitefield") ? "Whitefield" : keys[0];
    elements.localityExplorerSelect.value = defaultKey;
    renderSelectedLocality(defaultKey);

    if (elements.applyLocalityToPredictorBtn) {
      elements.applyLocalityToPredictorBtn.onclick = () => {
        const selKey = elements.localityExplorerSelect.value;
        const b = benchmarks[selKey];
        const locName = b ? (b.locality || selKey) : selKey;
        elements.locationInput.value = locName;
        const predictSection = document.getElementById("predict");
        if (predictSection) {
          predictSection.scrollIntoView({ behavior: "smooth" });
        }
        showToast(`Loaded ${locName} into predictor`, "info");
      };
    }
  }

  function setupMetroSpectrum(insights) {
    if (!elements.metroChipsGrid || !Array.isArray(insights.metro_comparisons)) return;
    elements.metroChipsGrid.innerHTML = insights.metro_comparisons
      .map(m => `
        <div class="metro-chip" style="cursor:pointer;" onclick="window.quickJumpLocation('${escapeHtml(m.city)}')">
          <div class="metro-chip-city">${escapeHtml(m.city)}</div>
          <div class="metro-chip-tier">${escapeHtml(m.tier)}</div>
          <div class="metro-chip-pps">₹${Number(m.avg_pps_rupees).toLocaleString("en-IN")} <span style="font-size:0.75rem; font-weight:normal; color:var(--text-muted);">/ sq ft</span></div>
          <div class="metro-chip-avg">Avg: ₹${Number(m.avg_price_lakhs).toFixed(1)} Lakhs</div>
        </div>
      `)
      .join("");
  }

  function updateKpis(summary) {
    if (!summary) return;
    const kpiListings = document.getElementById("kpiListings");
    const kpiMedianPrice = document.getElementById("kpiMedianPrice");
    const kpiAvgPPS = document.getElementById("kpiAvgPPS");
    const kpiLocations = document.getElementById("kpiLocations");

    if (kpiListings) kpiListings.textContent = Number(summary.total_listings || 10228).toLocaleString("en-IN");
    if (kpiMedianPrice) kpiMedianPrice.textContent = `₹${Number(summary.median_price_lakhs || 70).toFixed(2)} L`;
    if (kpiAvgPPS) kpiAvgPPS.textContent = `₹${Number(summary.avg_pps_rupees || 5640).toLocaleString("en-IN")}`;
    if (kpiLocations) kpiLocations.textContent = "560+";
  }

  function getChartColors() {
    const isDark = state.theme === "dark";
    return {
      textColor: isDark ? "#CBD5E1" : "#33435C",
      gridColor: isDark ? "rgba(148, 163, 184, 0.12)" : "rgba(197, 168, 128, 0.22)",
      accentBlue: isDark ? "#3B82F6" : "#0B192C",
      accentCyan: isDark ? "#D4AF37" : "#C5A880",
      accentGold: isDark ? "#D4AF37" : "#C5A880",
      accentGreen: "#10B981",
      accentPurple: isDark ? "#8B5CF6" : "#4F46E5",
      accentOrange: "#F59E0B",
    };
  }

  function initCharts(insights) {
    if (typeof window.Chart === "undefined") {
      console.warn("Chart.js not available yet");
      return;
    }
    const colors = getChartColors();

    // -----------------------------------------------------------------------
    // Chart 1: Price Distribution
    // -----------------------------------------------------------------------
    const priceDistCtx = document.getElementById("priceDistChart");
    if (priceDistCtx && insights.price_distribution) {
      destroyChart("priceDist");
      const dist = insights.price_distribution;
      const expectedOrder = ["< ₹50L", "₹50L - ₹1Cr", "₹1Cr - ₹1.5Cr", "₹1.5Cr - ₹2Cr", "₹2Cr - ₹3Cr", "> ₹3Cr"];
      const labels = expectedOrder.filter((k) => k in dist).concat(Object.keys(dist).filter((k) => !expectedOrder.includes(k)));
      const values = labels.map((k) => Number(dist[k]) || 0);
      const totalProperties = values.reduce((sum, v) => sum + v, 0);

      state.charts.priceDist = new Chart(priceDistCtx, {
        type: "bar",
        data: {
          labels: labels,
          datasets: [
            {
              label: "Transactions Count",
              data: values,
              backgroundColor: "rgba(59, 130, 246, 0.75)",
              borderColor: "#3B82F6",
              borderWidth: 1.5,
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                title: (items) => `Price Bracket: ${items[0].label}`,
                label: (ctx) => {
                  const count = Number(ctx.raw || 0);
                  const pct = totalProperties > 0 ? ((count / totalProperties) * 100).toFixed(1) : 0;
                  return ` Volume: ${count.toLocaleString("en-IN")} properties (${pct}%)`;
                },
                afterLabel: (ctx) => {
                  const bracket = ctx.label;
                  if (bracket.includes("< ₹50L")) return " Tier: Budget / Affordable Housing";
                  if (bracket.includes("₹50L - ₹1Cr")) return " Tier: Mid-Segment Residential";
                  if (bracket.includes("₹1Cr - ₹1.5Cr")) return " Tier: Upper Mid-Segment";
                  if (bracket.includes("₹1.5Cr - ₹2Cr")) return " Tier: Premium Residential";
                  if (bracket.includes("₹2Cr - ₹3Cr")) return " Tier: Luxury Residential";
                  if (bracket.includes("> ₹3Cr")) return " Tier: Ultra-Luxury Properties";
                  return "";
                },
              },
            },
          },
          scales: {
            x: {
              title: { display: true, text: "Price Range (Lakhs & Crores)", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { display: false },
            },
            y: {
              title: { display: true, text: "Verified Transactions Count", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { color: colors.gridColor },
            },
          },
        },
      });
      setChartOverlay("statusPriceDist", {});
    } else {
      setChartOverlay("statusPriceDist", { error: true, title: "No Data", message: "Price distribution data unavailable." });
    }

    // -----------------------------------------------------------------------
    // Chart 2: BHK vs Price & Size
    // -----------------------------------------------------------------------
    const bhkDistCtx = document.getElementById("bhkDistChart");
    if (bhkDistCtx && insights.bhk_distribution) {
      destroyChart("bhkDist");
      const bhkData = insights.bhk_distribution;
      const validKeys = Object.keys(bhkData).filter((k) => {
        const item = bhkData[k];
        return item && typeof item.avg_price_lakhs === "number" && typeof item.avg_sqft === "number";
      });

      const avgPrices = validKeys.map((k) => bhkData[k].avg_price_lakhs);
      const avgSqfts = validKeys.map((k) => bhkData[k].avg_sqft);

      state.charts.bhkDist = new Chart(bhkDistCtx, {
        type: "bar",
        data: {
          labels: validKeys,
          datasets: [
            {
              label: "Avg Price (₹ Lakhs)",
              data: avgPrices,
              backgroundColor: "rgba(56, 189, 248, 0.75)",
              borderColor: "#38BDF8",
              borderWidth: 1.5,
              borderRadius: 6,
              yAxisID: "y",
            },
            {
              label: "Avg Area (Sq Ft)",
              data: avgSqfts,
              type: "line",
              borderColor: "#8B5CF6",
              backgroundColor: "rgba(139, 92, 246, 0.15)",
              borderWidth: 2.5,
              tension: 0.35,
              pointRadius: 4,
              pointBackgroundColor: "#8B5CF6",
              yAxisID: "y1",
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              position: "top",
              labels: { color: colors.textColor, font: { family: "Inter", size: 11 } },
            },
            tooltip: {
              callbacks: {
                title: (items) => `Configuration: ${items[0].label}`,
                label: (ctx) => {
                  if (ctx.datasetIndex === 0) {
                    const lakhs = Number(ctx.raw || 0);
                    const inr = Math.round(lakhs * 100000);
                    return ` Avg Valuation: ₹${lakhs.toFixed(2)} Lakhs (Approx. ₹${inr.toLocaleString("en-IN")})`;
                  } else {
                    const sqft = Number(ctx.raw || 0);
                    return ` Avg Floor Space: ${sqft.toLocaleString("en-IN")} sq ft`;
                  }
                },
              },
            },
          },
          scales: {
            x: {
              title: { display: true, text: "Bedrooms Count (BHK)", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { display: false },
            },
            y: {
              position: "left",
              title: { display: true, text: "Valuation (₹ Lakhs)", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 }, callback: (v) => `₹${v}L` },
              grid: { color: colors.gridColor },
            },
            y1: {
              position: "right",
              title: { display: true, text: "Floor Space (Sq Ft)", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 }, callback: (v) => `${v} sqft` },
              grid: { display: false },
            },
          },
        },
      });
      setChartOverlay("statusBhkDist", {});
    } else {
      setChartOverlay("statusBhkDist", { error: true, title: "No Data", message: "BHK distribution data unavailable." });
    }

    // -----------------------------------------------------------------------
    // Chart 3: Top 10 Benchmark Localities
    // -----------------------------------------------------------------------
    const topLocCtx = document.getElementById("topLocChart");
    if (topLocCtx && insights.top_locations && insights.top_locations.length > 0) {
      destroyChart("topLoc");
      const validLocs = insights.top_locations.filter(
        (l) => l && l.location && typeof l.listing_count === "number" && typeof l.avg_price_lakhs === "number"
      );
      const locNames = validLocs.map((l) => l.location);
      const listingCounts = validLocs.map((l) => l.listing_count);

      state.charts.topLoc = new Chart(topLocCtx, {
        type: "bar",
        data: {
          labels: locNames,
          datasets: [
            {
              label: "Listing Count",
              data: listingCounts,
              backgroundColor: "rgba(59, 130, 246, 0.75)",
              borderColor: "#3B82F6",
              borderWidth: 1.5,
              borderRadius: 4,
            },
          ],
        },
        options: {
          indexAxis: "y",
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                title: (items) => `Locality: ${items[0].label}`,
                label: (ctx) => {
                  const item = validLocs[ctx.dataIndex] || {};
                  return ` Listings: ${Number(ctx.raw).toLocaleString("en-IN")} properties (Avg Price: ₹${item.avg_price_lakhs || 0}L)`;
                },
              },
            },
          },
          scales: {
            x: {
              title: { display: true, text: "Listing Volume (Number of Properties)", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { color: colors.gridColor },
            },
            y: {
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { display: false },
            },
          },
        },
      });
      setChartOverlay("statusTopLoc", {});
    } else {
      setChartOverlay("statusTopLoc", { error: true, title: "No Data", message: "Top localities data unavailable." });
    }

    // -----------------------------------------------------------------------
    // Chart 4: Area vs Price Valuation Curve
    // -----------------------------------------------------------------------
    const areaPriceCtx = document.getElementById("areaPriceChart");
    if (areaPriceCtx && insights.area_vs_price && insights.area_vs_price.length > 0) {
      destroyChart("areaPrice");
      const validPoints = insights.area_vs_price.filter(
        (p) => p && typeof p.sqft === "number" && typeof p.avg_price === "number"
      );
      const sqftPoints = validPoints.map((p) => p.sqft);
      const pricePoints = validPoints.map((p) => p.avg_price);

      state.charts.areaPrice = new Chart(areaPriceCtx, {
        type: "line",
        data: {
          labels: sqftPoints.map((s) => `${s} sq ft`),
          datasets: [
            {
              label: "Average Price (₹ Lakhs)",
              data: pricePoints,
              borderColor: "#38BDF8",
              backgroundColor: "rgba(56, 189, 248, 0.12)",
              fill: true,
              borderWidth: 2.5,
              tension: 0.35,
              pointBackgroundColor: "#38BDF8",
              pointRadius: 4,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
            tooltip: {
              callbacks: {
                title: (items) => `Built-Up Area: ${items[0].label}`,
                label: (ctx) => {
                  const lakhs = Number(ctx.raw || 0);
                  const inr = Math.round(lakhs * 100000);
                  return ` Avg Valuation: ₹${lakhs.toFixed(2)} Lakhs (Approx. ₹${inr.toLocaleString("en-IN")})`;
                },
              },
            },
          },
          scales: {
            x: {
              title: { display: true, text: "Floor Area (Square Feet)", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { display: false },
            },
            y: {
              title: { display: true, text: "Average Valuation (₹ Lakhs)", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 }, callback: (v) => `₹${v}L` },
              grid: { color: colors.gridColor },
            },
          },
        },
      });
      setChartOverlay("statusAreaPrice", {});
    } else {
      setChartOverlay("statusAreaPrice", { error: true, title: "No Data", message: "Area vs price curve data unavailable." });
    }

    // -----------------------------------------------------------------------
    // Chart 5: Model Architecture Comparison
    // -----------------------------------------------------------------------
    const modelCompCtx = document.getElementById("modelComparisonChart");
    if (modelCompCtx && insights.model_comparison) {
      destroyChart("modelComparison");
      const ridge = insights.model_comparison.ridge_regression || {};
      const rf = insights.model_comparison.random_forest || {};

      state.charts.modelComparison = new Chart(modelCompCtx, {
        type: "bar",
        data: {
          labels: ["Test R² Accuracy (%)", "Mean Absolute Error (₹ Lakhs)", "Root Mean Squared Error (₹ Lakhs)"],
          datasets: [
            {
              label: "Ridge Regression (Selected)",
              data: [
                Number(ridge.accuracy_percentage || ridge.test_r2_score * 100 || 77.42),
                Number(ridge.mae_lakhs || 18.6),
                Number(ridge.rmse_lakhs || 33.4),
              ],
              backgroundColor: "rgba(16, 185, 129, 0.8)",
              borderColor: "#10B981",
              borderWidth: 1.5,
              borderRadius: 6,
            },
            {
              label: "Random Forest Regressor",
              data: [
                Number(rf.accuracy_percentage || rf.test_r2_score * 100 || 75.81),
                Number(rf.mae_lakhs || 18.81),
                Number(rf.rmse_lakhs || 34.57),
              ],
              backgroundColor: "rgba(148, 163, 184, 0.5)",
              borderColor: "#94A3B8",
              borderWidth: 1.5,
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              position: "top",
              labels: { color: colors.textColor, font: { family: "Inter", size: 12 } },
            },
            tooltip: {
              callbacks: {
                title: (items) => items[0].label,
                label: (ctx) => {
                  const val = Number(ctx.raw || 0);
                  if (ctx.dataIndex === 0) {
                    return ` ${ctx.dataset.label}: ${val.toFixed(2)}% (Variance Explained)`;
                  } else if (ctx.dataIndex === 1) {
                    const inr = Math.round(val * 100000);
                    return ` ${ctx.dataset.label} MAE: ₹${val.toFixed(2)} Lakhs (₹${inr.toLocaleString("en-IN")})`;
                  } else {
                    const inr = Math.round(val * 100000);
                    return ` ${ctx.dataset.label} RMSE: ₹${val.toFixed(2)} Lakhs (₹${inr.toLocaleString("en-IN")})`;
                  }
                },
              },
            },
          },
          scales: {
            x: {
              title: { display: true, text: "Evaluation Metric", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { display: false },
            },
            y: {
              title: { display: true, text: "Metric Magnitude", color: colors.textColor, font: { size: 11, family: "Inter" } },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { color: colors.gridColor },
            },
          },
        },
      });
      setChartOverlay("statusModelComp", {});
    } else {
      setChartOverlay("statusModelComp", { error: true, title: "No Data", message: "Model comparison data unavailable." });
    }
  }

  // Filter Chart 2: BHK vs Average Valuation
  function filterBhkChart(filter) {
    state.bhkFilter = filter;
    if (!state.insightsData || !state.insightsData.bhk_distribution || !state.charts.bhkDist) return;

    const dist = state.insightsData.bhk_distribution;
    let keys = Object.keys(dist).filter((k) => {
      const item = dist[k];
      if (!item || typeof item.avg_price_lakhs !== "number" || typeof item.avg_sqft !== "number") return false;
      if (filter === "compact") return k === "1 BHK" || k === "2 BHK";
      if (filter === "spacious") return k !== "1 BHK" && k !== "2 BHK";
      return true;
    });

    const avgPrices = keys.map((k) => dist[k].avg_price_lakhs);
    const avgSqfts = keys.map((k) => dist[k].avg_sqft);

    state.charts.bhkDist.data.labels = keys;
    state.charts.bhkDist.data.datasets[0].data = avgPrices;
    state.charts.bhkDist.data.datasets[1].data = avgSqfts;
    state.charts.bhkDist.update();
  }

  // Sort Chart 3: Top 10 Localities (Volume vs Price)
  function sortTopLocChart(sortMode) {
    state.topLocSort = sortMode;
    if (!state.insightsData || !state.insightsData.top_locations || !state.charts.topLoc) return;

    const validLocs = state.insightsData.top_locations.filter(
      (l) => l && l.location && typeof l.listing_count === "number" && typeof l.avg_price_lakhs === "number"
    );
    let locs = [...validLocs];

    if (sortMode === "price") {
      locs.sort((a, b) => b.avg_price_lakhs - a.avg_price_lakhs);
      state.charts.topLoc.data.labels = locs.map((l) => l.location);
      state.charts.topLoc.data.datasets[0].label = "Average Price (₹ Lakhs)";
      state.charts.topLoc.data.datasets[0].data = locs.map((l) => l.avg_price_lakhs);
      state.charts.topLoc.data.datasets[0].backgroundColor = "rgba(56, 189, 248, 0.75)";
      state.charts.topLoc.data.datasets[0].borderColor = "#38BDF8";
      if (state.charts.topLoc.options.scales.x.title) {
        state.charts.topLoc.options.scales.x.title.text = "Average Valuation (₹ Lakhs)";
      }
      state.charts.topLoc.options.plugins.tooltip.callbacks.label = (ctx) => {
        const item = locs[ctx.dataIndex] || {};
        return ` Avg Price: ₹${Number(ctx.raw).toFixed(2)} Lakhs (Vol: ${item.listing_count || 0} listings, Rate: ₹${item.avg_pps_rupees || 0}/sqft)`;
      };
    } else {
      locs.sort((a, b) => b.listing_count - a.listing_count);
      state.charts.topLoc.data.labels = locs.map((l) => l.location);
      state.charts.topLoc.data.datasets[0].label = "Historical Listings Count";
      state.charts.topLoc.data.datasets[0].data = locs.map((l) => l.listing_count);
      state.charts.topLoc.data.datasets[0].backgroundColor = "rgba(59, 130, 246, 0.75)";
      state.charts.topLoc.data.datasets[0].borderColor = "#3B82F6";
      if (state.charts.topLoc.options.scales.x.title) {
        state.charts.topLoc.options.scales.x.title.text = "Listing Volume (Number of Properties)";
      }
      state.charts.topLoc.options.plugins.tooltip.callbacks.label = (ctx) => {
        const item = locs[ctx.dataIndex] || {};
        return ` Listings: ${Number(ctx.raw).toLocaleString("en-IN")} properties (Avg Price: ₹${item.avg_price_lakhs || 0}L)`;
      };
    }
    state.charts.topLoc.update();
  }

  function updateChartTheme() {
    const colors = getChartColors();
    Object.values(state.charts).forEach((chart) => {
      if (!chart || typeof chart.update !== "function") return;
      if (chart.options.scales) {
        Object.values(chart.options.scales).forEach((axis) => {
          if (axis.ticks) axis.ticks.color = colors.textColor;
          if (axis.title) axis.title.color = colors.textColor;
          if (axis.grid && axis.grid.display !== false) axis.grid.color = colors.gridColor;
        });
      }
      if (chart.options.plugins && chart.options.plugins.legend && chart.options.plugins.legend.labels) {
        chart.options.plugins.legend.labels.color = colors.textColor;
      }
      chart.update();
    });
  }

  // Attach filter & sort event listeners once
  if (elements.bhkFilterGroup) {
    const bhkBtns = elements.bhkFilterGroup.querySelectorAll(".btn-filter");
    bhkBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        bhkBtns.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        filterBhkChart(btn.dataset.filter);
      });
    });
  }

  if (elements.topLocSortGroup) {
    const sortBtns = elements.topLocSortGroup.querySelectorAll(".btn-filter");
    sortBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        sortBtns.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        sortTopLocChart(btn.dataset.sort);
      });
    });
  }

  // =========================================================================
  // Prediction History (SQLite with Filtering, Sorting & Pagination)
  // =========================================================================

  async function loadHistoryLocations() {
    if (!elements.historyLocalitySelect) return;
    try {
      const res = await fetch("/api/history/locations", { headers: getAuthHeaders() });
      if (!res.ok) return;
      const data = await res.json();
      const currentVal = elements.historyLocalitySelect.value;
      elements.historyLocalitySelect.innerHTML = `<option value="all">All Localities</option>`;
      if (Array.isArray(data.locations)) {
        data.locations.forEach((loc) => {
          const opt = document.createElement("option");
          opt.value = loc;
          opt.textContent = loc;
          if (loc === currentVal) opt.selected = true;
          elements.historyLocalitySelect.appendChild(opt);
        });
      }
    } catch (err) {
      console.warn("Could not load history locality options:", err);
    }
  }

  function getHistoryQueryParams(page = 1) {
    const params = new URLSearchParams();
    params.set("page", page);
    params.set("limit", state.historyPagination.limit);

    const search = elements.historySearchInput ? elements.historySearchInput.value.trim() : "";
    if (search) params.set("search", search);

    const loc = elements.historyLocalitySelect ? elements.historyLocalitySelect.value : "all";
    if (loc && loc !== "all") params.set("location", loc);

    const dateFilter = elements.historyDateSelect ? elements.historyDateSelect.value : "all";
    if (dateFilter === "today") {
      const d = new Date();
      d.setHours(0, 0, 0, 0);
      params.set("date_from", d.toISOString());
    } else if (dateFilter === "7days") {
      const d = new Date(Date.now() - 7 * 86400000);
      params.set("date_from", d.toISOString());
    } else if (dateFilter === "30days") {
      const d = new Date(Date.now() - 30 * 86400000);
      params.set("date_from", d.toISOString());
    }

    params.set("sort_by", state.historyPagination.sortBy);
    params.set("sort_order", state.historyPagination.sortOrder);
    return params;
  }

  async function loadHistory(page = 1) {
    if (!state.isAuthenticated) {
      if (elements.historyGuestGate) elements.historyGuestGate.classList.remove("hidden");
      if (elements.historyControlsBar) elements.historyControlsBar.classList.add("hidden");
      if (elements.historyTablePanel) elements.historyTablePanel.classList.add("hidden");
      return;
    }

    if (elements.historyGuestGate) elements.historyGuestGate.classList.add("hidden");
    if (elements.historyControlsBar) elements.historyControlsBar.classList.remove("hidden");
    if (elements.historyTablePanel) elements.historyTablePanel.classList.remove("hidden");

    if (elements.historyLoading) elements.historyLoading.classList.remove("hidden");
    if (elements.historyEmptyState) elements.historyEmptyState.classList.add("hidden");

    try {
      const params = getHistoryQueryParams(page);
      const res = await fetch(`/api/history?${params.toString()}`, {
        headers: getAuthHeaders(),
      });
      if (res.status === 401) {
        state.isAuthenticated = false;
        state.user = null;
        updateAuthUI();
        return;
      }
      if (!res.ok) throw new Error("Could not fetch history");
      const data = await res.json();

      state.historyRecords = data.history || [];
      state.historyPagination.page = data.page || page;
      state.historyPagination.totalPages = data.total_pages || 1;
      state.historyPagination.total = data.total || 0;

      renderHistoryTable(state.historyRecords);
      updatePaginationControls();
    } catch (err) {
      console.error("Failed to load history:", err);
      showToast("Could not load prediction history", "error");
    } finally {
      if (elements.historyLoading) elements.historyLoading.classList.add("hidden");
    }
  }

  function updatePaginationControls() {
    if (elements.historyRecordCount) {
      elements.historyRecordCount.textContent = `${state.historyPagination.total} record(s) recorded`;
    }
    if (elements.pageInfoText) {
      elements.pageInfoText.textContent = `Page ${state.historyPagination.page} of ${state.historyPagination.totalPages || 1}`;
    }
    if (elements.prevPageBtn) {
      elements.prevPageBtn.disabled = state.historyPagination.page <= 1;
    }
    if (elements.nextPageBtn) {
      elements.nextPageBtn.disabled = state.historyPagination.page >= state.historyPagination.totalPages;
    }
  }

  async function downloadHistoryPdf(recordId, locName = "Property") {
    try {
      showToast("Compiling official PDF Valuation Certificate...", "info");
      const res = await fetch(`/api/history/${recordId}/pdf`, {
        headers: getAuthHeaders(),
      });
      if (!res.ok) {
        let errMsg = "Failed to download PDF certificate";
        try {
          const errData = await res.json();
          if (errData.error) errMsg = errData.error;
        } catch (_) {}
        throw new Error(errMsg);
      }
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const safeLoc = String(locName || "Property").replace(/[^A-Za-z0-9_-]+/g, "_");
      a.download = `HomeValue_Valuation_Report_${safeLoc}_${recordId}.pdf`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
      showToast("PDF valuation certificate downloaded!", "success");
    } catch (err) {
      console.error("History PDF download failed:", err);
      showToast(err.message || "PDF download failed", "error");
    }
  }

  function renderHistoryTable(records) {
    const tbody = elements.historyTableBody;
    tbody.innerHTML = "";

    if (records.length === 0) {
      elements.historyEmptyState.classList.remove("hidden");
      return;
    }

    elements.historyEmptyState.classList.add("hidden");

    records.forEach((r) => {
      const tr = document.createElement("tr");
      const formattedDate = new Date(r.timestamp).toLocaleString("en-IN", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });

      const isLand = r.property_type === "land";
      tr.innerHTML = `
        <td>${formattedDate}</td>
        <td class="table-location">${escapeHtml(r.location)}</td>
        <td>${Number(r.total_sqft).toLocaleString("en-IN")} sq ft</td>
        <td>${isLand ? "Plot / Site" : `${r.bhk} BHK`}</td>
        <td>${isLand ? "—" : `${r.bath} Bath`}</td>
        <td class="table-price">₹${Number(r.predicted_price_lakhs || 0).toFixed(2)} L</td>
        <td class="table-pps">₹${Number(r.price_per_sqft || 0).toLocaleString("en-IN")}</td>
        <td>
          <div class="table-actions">
            <button class="btn-table-action pdf-btn" data-id="${r.id}" title="Download Official PDF Certificate">
              <i data-lucide="file-down"></i>
            </button>
            <button class="btn-table-action view-btn" data-id="${r.id}" title="View Details">
              <i data-lucide="eye"></i>
            </button>
            <button class="btn-table-action delete-btn delete" data-id="${r.id}" title="Delete Record">
              <i data-lucide="trash-2"></i>
            </button>
          </div>
        </td>
      `;

      // Download PDF certificate button
      const pdfBtn = tr.querySelector(".pdf-btn");
      if (pdfBtn) {
        pdfBtn.addEventListener("click", () => downloadHistoryPdf(r.id, r.location));
      }

      // View details button
      tr.querySelector(".view-btn").addEventListener("click", () => openDetailsModal(r));

      // Delete button
      tr.querySelector(".delete-btn").addEventListener("click", () => {
        openConfirmModal(
          "Delete Record",
          `Are you sure you want to delete this prediction for ${r.location}?`,
          async () => {
            await deleteHistoryItem(r.id);
          }
        );
      });

      tbody.appendChild(tr);
    });

    if (window.lucide) window.lucide.createIcons();
  }

  // Search History with Debounce
  let searchDebounceTimer = null;
  if (elements.historySearchInput) {
    elements.historySearchInput.addEventListener("input", () => {
      clearTimeout(searchDebounceTimer);
      searchDebounceTimer = setTimeout(() => {
        loadHistory(1);
      }, 250);
    });
  }

  // Filter Dropdown Listeners
  if (elements.historyLocalitySelect) {
    elements.historyLocalitySelect.addEventListener("change", () => loadHistory(1));
  }
  if (elements.historyDateSelect) {
    elements.historyDateSelect.addEventListener("change", () => loadHistory(1));
  }
  if (elements.historySortSelect) {
    elements.historySortSelect.addEventListener("change", (e) => {
      const val = e.target.value;
      if (val === "timestamp_desc") {
        state.historyPagination.sortBy = "timestamp";
        state.historyPagination.sortOrder = "desc";
      } else if (val === "timestamp_asc") {
        state.historyPagination.sortBy = "timestamp";
        state.historyPagination.sortOrder = "asc";
      } else if (val === "price_desc") {
        state.historyPagination.sortBy = "predicted_price_lakhs";
        state.historyPagination.sortOrder = "desc";
      } else if (val === "price_asc") {
        state.historyPagination.sortBy = "predicted_price_lakhs";
        state.historyPagination.sortOrder = "asc";
      } else if (val === "sqft_desc") {
        state.historyPagination.sortBy = "total_sqft";
        state.historyPagination.sortOrder = "desc";
      }
      loadHistory(1);
    });
  }

  // Sortable Column Headers Click
  if (elements.sortableHeaders && elements.sortableHeaders.length > 0) {
    elements.sortableHeaders.forEach((th) => {
      th.addEventListener("click", () => {
        const col = th.dataset.col;
        if (!col) return;
        if (state.historyPagination.sortBy === col) {
          state.historyPagination.sortOrder = state.historyPagination.sortOrder === "asc" ? "desc" : "asc";
        } else {
          state.historyPagination.sortBy = col;
          state.historyPagination.sortOrder = "desc";
        }
        loadHistory(1);
      });
    });
  }

  // Pagination Next / Prev Listeners
  if (elements.prevPageBtn) {
    elements.prevPageBtn.addEventListener("click", () => {
      if (state.historyPagination.page > 1) {
        loadHistory(state.historyPagination.page - 1);
      }
    });
  }
  if (elements.nextPageBtn) {
    elements.nextPageBtn.addEventListener("click", () => {
      if (state.historyPagination.page < state.historyPagination.totalPages) {
        loadHistory(state.historyPagination.page + 1);
      }
    });
  }

  // Refresh History
  if (elements.refreshHistoryBtn) {
    elements.refreshHistoryBtn.addEventListener("click", () => {
      loadHistory(state.historyPagination.page);
      loadHistoryLocations();
      showToast("Prediction history refreshed", "info");
    });
  }

  // Export Filtered CSV
  if (elements.exportHistoryBtn) {
    elements.exportHistoryBtn.addEventListener("click", async () => {
      try {
        const params = getHistoryQueryParams(1);
        params.delete("page");
        params.delete("limit");
        showToast("Exporting filtered prediction log to CSV...", "info");
        const res = await fetch(`/api/history/export?${params.toString()}`, {
          headers: getAuthHeaders(),
        });
        if (!res.ok) {
          let errMsg = "CSV export failed";
          try {
            const errData = await res.json();
            if (errData.error) errMsg = errData.error;
          } catch (_) {}
          throw new Error(errMsg);
        }
        const blob = await res.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "homevalue_ai_my_predictions.csv";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
        showToast("Prediction history CSV exported!", "success");
      } catch (err) {
        console.error("CSV export error:", err);
        showToast(err.message || "Failed to export CSV", "error");
      }
    });
  }

  // Clear All History
  if (elements.clearHistoryBtn) {
    elements.clearHistoryBtn.addEventListener("click", () => {
      openConfirmModal(
        "Clear All History",
        "Are you sure you want to permanently clear all prediction logs? This action cannot be undone.",
        async () => {
          try {
            const res = await fetch("/api/history", { method: "DELETE", headers: getAuthHeaders() });
            if (!res.ok) throw new Error("Clear history failed");
            showToast("All prediction history cleared", "success");
            loadHistory(1);
            loadHistoryLocations();
          } catch (err) {
            console.error("Error clearing history:", err);
            showToast("Failed to clear history records", "error");
          }
        }
      );
    });
  }

  async function deleteHistoryItem(id) {
    try {
      const res = await fetch(`/api/history/${id}`, { method: "DELETE", headers: getAuthHeaders() });
      if (!res.ok) throw new Error("Delete failed");
      showToast("Record successfully deleted", "success");
      loadHistory(state.historyPagination.page);
      loadHistoryLocations();
    } catch (err) {
      console.error("Error deleting record:", err);
      showToast("Failed to delete record", "error");
    }
  }

  // =========================================================================
  // Modals Management
  // =========================================================================
  let confirmCallback = null;

  function openConfirmModal(title, message, onConfirm) {
    elements.confirmTitle.textContent = title;
    elements.confirmMessage.textContent = message;
    confirmCallback = onConfirm;
    elements.confirmModal.classList.remove("hidden");
  }

  function closeConfirmModal() {
    elements.confirmModal.classList.add("hidden");
    confirmCallback = null;
  }

  elements.cancelModalBtn.addEventListener("click", closeConfirmModal);
  elements.acceptModalBtn.addEventListener("click", () => {
    if (confirmCallback) confirmCallback();
    closeConfirmModal();
  });

  // Details Modal
  function openDetailsModal(record) {
    elements.detailsTimestamp.textContent = `Recorded on ${new Date(record.timestamp).toLocaleString("en-IN")}`;
    const isLand = record.property_type === "land";

    elements.detailsBody.innerHTML = `
      <div class="result-price-box" style="margin-bottom: 1.5rem;">
        <div class="price-primary">
          <span class="rupee-symbol">₹</span>
          <span class="price-digits">${Number(record.predicted_price_lakhs || 0).toFixed(2)}</span>
          <span class="price-suffix">Lakhs</span>
        </div>
        <div class="price-secondary">₹${Number(record.predicted_price_rupees || 0).toLocaleString("en-IN")}</div>
        <div class="price-metric-badge">₹${Number(record.price_per_sqft || 0).toLocaleString("en-IN")} / sq ft</div>
      </div>
      <div class="property-summary-specs mb-4">
        <div class="summary-spec">
          <span class="spec-label">Locality</span>
          <span class="spec-value">${escapeHtml(record.location)}</span>
        </div>
        <div class="summary-spec">
          <span class="spec-label">Floor Area</span>
          <span class="spec-value">${Number(record.total_sqft).toLocaleString("en-IN")} sq ft</span>
        </div>
        <div class="summary-spec">
          <span class="spec-label">Bedrooms</span>
          <span class="spec-value">${isLand ? "Plot / Site" : `${record.bhk} BHK`}</span>
        </div>
        <div class="summary-spec">
          <span class="spec-label">Bathrooms</span>
          <span class="spec-value">${isLand ? "N/A (Land)" : `${record.bath} Bath`}</span>
        </div>
      </div>
      <div class="model-metadata-card">
        <div class="metadata-col">
          <span class="meta-label">Model Engine</span>
          <span class="meta-val">${escapeHtml(record.model_name)}</span>
        </div>
        <div class="metadata-col">
          <span class="meta-label">Test R² Score</span>
          <span class="meta-val text-success">77.42%</span>
        </div>
        <div class="metadata-col">
          <span class="meta-label">Record ID</span>
          <span class="meta-val">#${record.id}</span>
        </div>
      </div>
      <div style="margin-top:1.25rem; display:flex; justify-content:flex-end;">
        <button type="button" id="detailsModalPdfBtn" class="btn btn-gold btn-sm">
          <i data-lucide="file-down"></i> Download Official PDF Report
        </button>
      </div>
    `;

    const detailsPdfBtn = elements.detailsBody.querySelector("#detailsModalPdfBtn");
    if (detailsPdfBtn) {
      detailsPdfBtn.addEventListener("click", () => downloadHistoryPdf(record.id, record.location));
    }

    elements.detailsModal.classList.remove("hidden");
    if (window.lucide) window.lucide.createIcons();
  }

  function closeDetailsModal() {
    elements.detailsModal.classList.add("hidden");
  }

  elements.closeDetailsBtn.addEventListener("click", closeDetailsModal);
  elements.closeDetailsBtn2.addEventListener("click", closeDetailsModal);
  elements.printDetailsBtn.addEventListener("click", () => window.print());


  // Close modals on Escape key or backdrop click
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeConfirmModal();
      closeDetailsModal();
      closeAuthModal();
    }
  });

  [elements.confirmModal, elements.detailsModal, elements.authModal].forEach((modal) => {
    if (!modal) return;
    modal.addEventListener("click", (e) => {
      if (e.target === modal) {
        closeConfirmModal();
        closeDetailsModal();
        closeAuthModal();
      }
    });
  });

  // =========================================================================
  // Initialize Application
  // =========================================================================
  checkApiHealth();
  checkAuthStatus();
  loadLocations();
  loadInsights();

  // Initialize Lucide icons
  if (window.lucide) {
    window.lucide.createIcons();
  }
});

