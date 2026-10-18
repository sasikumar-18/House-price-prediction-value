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
    theme: localStorage.getItem("homevalue_theme") || "dark",
    locations: [],
    currentPrediction: null,
    insightsData: null,
    historyRecords: [],
    charts: {},
    activeSampleIndex: 0,
    samplePresets: [
      { location: "Whitefield", sqft: 1650, bhk: 3, bath: 2 },
      { location: "Indira Nagar", sqft: 2400, bhk: 4, bath: 3 },
      { location: "Electronic City", sqft: 1100, bhk: 2, bath: 2 },
      { location: "Sarjapur Road", sqft: 1850, bhk: 3, bath: 3 },
      { location: "Hebbal", sqft: 2100, bhk: 3, bath: 3 },
      { location: "HSR Layout", sqft: 2800, bhk: 4, bath: 4 },
    ],
  };

  // =========================================================================
  // DOM Elements
  // =========================================================================
  const elements = {
    themeToggle: document.getElementById("themeToggle"),
    systemStatus: document.getElementById("systemStatus"),
    statusLabel: document.getElementById("statusLabel"),
    mobileMenuBtn: document.getElementById("mobileMenuBtn"),
    closeDrawerBtn: document.getElementById("closeDrawerBtn"),
    mobileDrawer: document.getElementById("mobileDrawer"),
    drawerBackdrop: document.getElementById("drawerBackdrop"),
    toastContainer: document.getElementById("toastContainer"),

    // Form
    predictionForm: document.getElementById("predictionForm"),
    locationInput: document.getElementById("locationInput"),
    locationSuggestions: document.getElementById("locationSuggestions"),
    locationError: document.getElementById("locationError"),
    sqftInput: document.getElementById("sqftInput"),
    sqftLabel: document.getElementById("sqftLabel"),
    sqftChips: document.querySelectorAll(".sqft-chip"),
    sqftError: document.getElementById("sqftError"),
    bhkInput: document.getElementById("bhkInput"),
    bhkChips: document.querySelectorAll("#bhkChips .chip"),
    bhkError: document.getElementById("bhkError"),
    bathInput: document.getElementById("bathInput"),
    bathChips: document.querySelectorAll("#bathChips .chip"),
    bathError: document.getElementById("bathError"),
    submitPredictBtn: document.getElementById("submitPredictBtn"),
    predictSpinner: document.getElementById("predictSpinner"),
    predictBtnIcon: document.getElementById("predictBtnIcon"),
    predictBtnText: document.getElementById("predictBtnText"),
    predictStatusMsg: document.getElementById("predictStatusMsg"),
    sampleDataBtn: document.getElementById("sampleDataBtn"),
    resetFormBtn: document.getElementById("resetFormBtn"),

    // Result Card
    resultEmptyState: document.getElementById("resultEmptyState"),
    resultActiveState: document.getElementById("resultActiveState"),
    resultPriceLakhs: document.getElementById("resultPriceLakhs"),
    resultPriceRupees: document.getElementById("resultPriceRupees"),
    resultPricePerSqft: document.getElementById("resultPricePerSqft"),
    confidenceRange: document.getElementById("confidenceRange"),
    summaryLocation: document.getElementById("summaryLocation"),
    summarySqft: document.getElementById("summarySqft"),
    summaryBhk: document.getElementById("summaryBhk"),
    summaryBath: document.getElementById("summaryBath"),
    summaryModelName: document.getElementById("summaryModelName"),
    summaryR2: document.getElementById("summaryR2"),
    summaryMAE: document.getElementById("summaryMAE"),
    downloadResultCsvBtn: document.getElementById("downloadResultCsvBtn"),
    printResultBtn: document.getElementById("printResultBtn"),
    predictAnotherBtn: document.getElementById("predictAnotherBtn"),

    // History
    historyTableBody: document.getElementById("historyTableBody"),
    historyEmptyState: document.getElementById("historyEmptyState"),
    historyLoading: document.getElementById("historyLoading"),
    historySearchInput: document.getElementById("historySearchInput"),
    historyRecordCount: document.getElementById("historyRecordCount"),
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
    if (!str) return "";
    return str
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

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
      item.innerHTML = `<span>No exact match found. You can select <strong>'Other'</strong></span>`;
      item.addEventListener("click", () => {
        elements.locationInput.value = "Other";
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
  // Chip Selectors & Form Controls
  // =========================================================================
  elements.sqftChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      elements.sqftChips.forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      const val = chip.dataset.sqft;
      elements.sqftInput.value = val;
      elements.sqftLabel.textContent = `${Number(val).toLocaleString("en-IN")} sq ft`;
      clearFieldError(elements.sqftError, elements.sqftInput);
    });
  });

  elements.sqftInput.addEventListener("input", (e) => {
    const val = e.target.value;
    if (val && !isNaN(val)) {
      elements.sqftLabel.textContent = `${Number(val).toLocaleString("en-IN")} sq ft`;
    }
    elements.sqftChips.forEach((c) => {
      c.classList.toggle("active", c.dataset.sqft === val);
    });
    clearFieldError(elements.sqftError, elements.sqftInput);
  });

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

  // Sample Data Button
  elements.sampleDataBtn.addEventListener("click", () => {
    const preset = state.samplePresets[state.activeSampleIndex];
    state.activeSampleIndex = (state.activeSampleIndex + 1) % state.samplePresets.length;

    elements.locationInput.value = preset.location;
    elements.sqftInput.value = preset.sqft;
    elements.sqftLabel.textContent = `${preset.sqft.toLocaleString("en-IN")} sq ft`;
    elements.sqftChips.forEach((c) => c.classList.toggle("active", Number(c.dataset.sqft) === preset.sqft));

    // BHK
    elements.bhkInput.value = preset.bhk;
    elements.bhkChips.forEach((c) => c.classList.toggle("active", Number(c.dataset.val) === preset.bhk));

    // Bath
    elements.bathInput.value = preset.bath;
    elements.bathChips.forEach((c) => c.classList.toggle("active", Number(c.dataset.val) === preset.bath));

    clearAllErrors();
    showToast(`Loaded sample property in ${preset.location}`, "info");
  });

  // Reset Button
  elements.resetFormBtn.addEventListener("click", () => {
    elements.locationInput.value = "";
    elements.sqftInput.value = "1500";
    elements.sqftLabel.textContent = "1,500 sq ft";
    elements.sqftChips.forEach((c) => c.classList.toggle("active", c.dataset.sqft === "1500"));

    elements.bhkInput.value = "3";
    elements.bhkChips.forEach((c) => c.classList.toggle("active", c.dataset.val === "3"));

    elements.bathInput.value = "2";
    elements.bathChips.forEach((c) => c.classList.toggle("active", c.dataset.val === "2"));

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

    // Location
    const loc = elements.locationInput.value.trim();
    if (!loc) {
      setFieldError(elements.locationError, elements.locationInput, "Please select or enter a Bengaluru locality.");
      isValid = false;
    }

    // Sq Ft
    const sqft = parseFloat(elements.sqftInput.value);
    if (isNaN(sqft) || sqft < 150 || sqft > 50000) {
      setFieldError(elements.sqftError, elements.sqftInput, "Total area must be between 150 and 50,000 sq ft.");
      isValid = false;
    }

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

    const payload = {
      location: elements.locationInput.value.trim(),
      total_sqft: parseFloat(elements.sqftInput.value),
      bhk: parseInt(elements.bhkInput.value, 10),
      bath: parseInt(elements.bathInput.value, 10),
    };

    // UI Loading state
    elements.submitPredictBtn.disabled = true;
    elements.predictSpinner.classList.remove("hidden");
    elements.predictBtnIcon.classList.add("hidden");
    elements.predictBtnText.textContent = "Computing Valuation...";
    elements.predictStatusMsg.classList.remove("hidden");

    try {
      const response = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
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
      showToast("Valuation estimate generated successfully!", "success");

      // Refresh prediction history
      loadHistory();
    } catch (err) {
      console.error("Prediction network error:", err);
      showToast("Network error: Unable to contact prediction server.", "error");
    } finally {
      elements.submitPredictBtn.disabled = false;
      elements.predictSpinner.classList.add("hidden");
      elements.predictBtnIcon.classList.remove("hidden");
      elements.predictBtnText.textContent = "Generate Price Prediction";
      elements.predictStatusMsg.classList.add("hidden");
    }
  });

  function renderResultCard(data) {
    const { prediction, property_details, model_metadata } = data;

    elements.resultPriceLakhs.textContent = prediction.price_lakhs.toFixed(2);
    elements.resultPriceRupees.textContent = `Approx. ${prediction.formatted_rupees}`;
    elements.resultPricePerSqft.textContent = prediction.formatted_price_per_sqft;

    if (prediction.confidence_range) {
      elements.confidenceRange.textContent = `${prediction.confidence_range.formatted_range} (${prediction.confidence_range.formatted_rupees_range})`;
    }

    elements.summaryLocation.textContent = property_details.location;
    elements.summarySqft.textContent = `${Number(property_details.total_sqft).toLocaleString("en-IN")} sq ft`;
    elements.summaryBhk.textContent = `${property_details.bhk} BHK`;
    elements.summaryBath.textContent = `${property_details.bath} Bath`;

    elements.summaryModelName.textContent = model_metadata.name;
    elements.summaryR2.textContent = `${(model_metadata.r2_score * 100).toFixed(2)}%`;
    elements.summaryMAE.textContent = `₹${model_metadata.mae_lakhs.toFixed(2)}L`;

    // Swap empty state with active result
    elements.resultEmptyState.classList.add("hidden");
    elements.resultActiveState.classList.remove("hidden");

    if (window.lucide) window.lucide.createIcons();
  }

  // Result card actions
  elements.downloadResultCsvBtn.addEventListener("click", () => {
    if (!state.currentPrediction) return;
    const p = state.currentPrediction;
    const csvContent =
      "data:text/csv;charset=utf-8," +
      "Metric,Value\n" +
      `Locality,"${p.property_details.location}"\n` +
      `Area Sq Ft,${p.property_details.total_sqft}\n` +
      `Bedrooms BHK,${p.property_details.bhk}\n` +
      `Bathrooms,${p.property_details.bath}\n` +
      `Estimated Price Lakhs,${p.prediction.price_lakhs}\n` +
      `Estimated Price INR,${p.prediction.price_rupees}\n` +
      `Price Per Sq Ft,${p.prediction.price_per_sqft}\n` +
      `Model Name,"${p.model_metadata.name}"\n` +
      `Test R2 Score,${p.model_metadata.r2_score}\n`;

    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `valuation_${p.property_details.location.replace(/\s+/g, "_")}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    showToast("Downloaded valuation CSV", "success");
  });

  elements.printResultBtn.addEventListener("click", () => {
    window.print();
  });

  elements.predictAnotherBtn.addEventListener("click", () => {
    elements.locationInput.focus();
    elements.locationInput.select();
    showToast("Ready for next property valuation", "info");
  });

  // =========================================================================
  // Market Insights & Chart.js Visualizations
  // =========================================================================
  async function loadInsights() {
    try {
      const res = await fetch("/api/insights");
      if (!res.ok) throw new Error("Could not fetch insights");
      const data = await res.json();
      state.insightsData = data.insights;

      updateKpis(data.insights.summary);
      initCharts(data.insights);
    } catch (err) {
      console.error("Failed to load insights:", err);
    }
  }

  function updateKpis(summary) {
    if (!summary) return;
    const kpiListings = document.getElementById("kpiListings");
    const kpiMedianPrice = document.getElementById("kpiMedianPrice");
    const kpiAvgPPS = document.getElementById("kpiAvgPPS");
    const kpiLocations = document.getElementById("kpiLocations");

    if (kpiListings) kpiListings.textContent = Number(summary.total_listings).toLocaleString("en-IN");
    if (kpiMedianPrice) kpiMedianPrice.textContent = `₹${summary.median_price_lakhs.toFixed(2)} L`;
    if (kpiAvgPPS) kpiAvgPPS.textContent = `₹${Number(summary.avg_pps_rupees).toLocaleString("en-IN")}`;
    if (kpiLocations) kpiLocations.textContent = "238";
  }

  function getChartColors() {
    const isDark = state.theme === "dark";
    return {
      textColor: isDark ? "#94A3B8" : "#475569",
      gridColor: isDark ? "rgba(30, 41, 59, 0.6)" : "rgba(226, 232, 240, 0.8)",
      accentBlue: "#3B82F6",
      accentCyan: "#06B6D4",
      accentGreen: "#10B981",
      accentPurple: "#8B5CF6",
      accentOrange: "#F59E0B",
    };
  }

  function initCharts(insights) {
    const colors = getChartColors();

    // Chart 1: Price Distribution
    const priceDistCtx = document.getElementById("priceDistChart");
    if (priceDistCtx && insights.price_distribution) {
      const labels = Object.keys(insights.price_distribution);
      const values = Object.values(insights.price_distribution);

      state.charts.priceDist = new Chart(priceDistCtx, {
        type: "bar",
        data: {
          labels: labels,
          datasets: [
            {
              label: "Transactions Count",
              data: values,
              backgroundColor: "rgba(59, 130, 246, 0.7)",
              borderColor: "#3B82F6",
              borderWidth: 1,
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
                label: (ctx) => ` ${ctx.raw.toLocaleString("en-IN")} properties`,
              },
            },
          },
          scales: {
            x: {
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { display: false },
            },
            y: {
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { color: colors.gridColor },
            },
          },
        },
      });
    }

    // Chart 2: BHK vs Price & Size
    const bhkDistCtx = document.getElementById("bhkDistChart");
    if (bhkDistCtx && insights.bhk_distribution) {
      const bhkKeys = Object.keys(insights.bhk_distribution);
      const avgPrices = bhkKeys.map((k) => insights.bhk_distribution[k].avg_price_lakhs);
      const avgSqfts = bhkKeys.map((k) => insights.bhk_distribution[k].avg_sqft);

      state.charts.bhkDist = new Chart(bhkDistCtx, {
        type: "bar",
        data: {
          labels: bhkKeys,
          datasets: [
            {
              label: "Avg Price (₹ Lakhs)",
              data: avgPrices,
              backgroundColor: "rgba(6, 182, 212, 0.75)",
              borderColor: "#06B6D4",
              borderWidth: 1,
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
          },
          scales: {
            x: {
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { display: false },
            },
            y: {
              position: "left",
              title: { display: true, text: "Lakhs (₹)", color: colors.textColor },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { color: colors.gridColor },
            },
            y1: {
              position: "right",
              title: { display: true, text: "Sq Ft", color: colors.textColor },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { display: false },
            },
          },
        },
      });
    }

    // Chart 3: Top 10 Locations
    const topLocCtx = document.getElementById("topLocChart");
    if (topLocCtx && insights.top_locations) {
      const locNames = insights.top_locations.map((l) => l.location);
      const listingCounts = insights.top_locations.map((l) => l.listing_count);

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
              borderWidth: 1,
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
                label: (ctx) => ` ${ctx.raw} verified transactions`,
              },
            },
          },
          scales: {
            x: {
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
    }

    // Chart 4: Area vs Price Curve
    const areaPriceCtx = document.getElementById("areaPriceChart");
    if (areaPriceCtx && insights.area_vs_price) {
      const sqftPoints = insights.area_vs_price.map((p) => p.sqft);
      const pricePoints = insights.area_vs_price.map((p) => p.avg_price);

      state.charts.areaPrice = new Chart(areaPriceCtx, {
        type: "line",
        data: {
          labels: sqftPoints.map((s) => `${s} sq ft`),
          datasets: [
            {
              label: "Average Price (₹ Lakhs)",
              data: pricePoints,
              borderColor: "#06B6D4",
              backgroundColor: "rgba(6, 182, 212, 0.12)",
              fill: true,
              borderWidth: 2.5,
              tension: 0.4,
              pointBackgroundColor: "#06B6D4",
              pointRadius: 4,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { display: false },
          },
          scales: {
            x: {
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { display: false },
            },
            y: {
              title: { display: true, text: "Price (₹ Lakhs)", color: colors.textColor },
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { color: colors.gridColor },
            },
          },
        },
      });
    }

    // Chart 5: Model Benchmarking
    const modelCompCtx = document.getElementById("modelComparisonChart");
    if (modelCompCtx && insights.model_comparison) {
      const ridge = insights.model_comparison.ridge_regression;
      const rf = insights.model_comparison.random_forest;

      state.charts.modelComparison = new Chart(modelCompCtx, {
        type: "bar",
        data: {
          labels: ["R² Accuracy (%)", "MAE Error (₹ Lakhs)", "RMSE Error (₹ Lakhs)"],
          datasets: [
            {
              label: "Ridge Regression (Selected)",
              data: [ridge.accuracy_percentage, ridge.mae_lakhs, ridge.rmse_lakhs],
              backgroundColor: "rgba(16, 185, 129, 0.8)",
              borderColor: "#10B981",
              borderWidth: 1,
              borderRadius: 6,
            },
            {
              label: "Random Forest Regressor",
              data: [rf.accuracy_percentage, rf.mae_lakhs, rf.rmse_lakhs],
              backgroundColor: "rgba(148, 163, 184, 0.5)",
              borderColor: "#94A3B8",
              borderWidth: 1,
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
          },
          scales: {
            x: {
              ticks: { color: colors.textColor, font: { family: "Inter", size: 12 } },
              grid: { display: false },
            },
            y: {
              ticks: { color: colors.textColor, font: { family: "Inter", size: 11 } },
              grid: { color: colors.gridColor },
            },
          },
        },
      });
    }
  }

  function updateChartTheme() {
    const colors = getChartColors();
    Object.values(state.charts).forEach((chart) => {
      if (!chart) return;
      if (chart.options.scales) {
        Object.values(chart.options.scales).forEach((axis) => {
          if (axis.ticks) axis.ticks.color = colors.textColor;
          if (axis.title) axis.title.color = colors.textColor;
          if (axis.grid && axis.grid.display !== false) axis.grid.color = colors.gridColor;
        });
      }
      if (chart.options.plugins && chart.options.plugins.legend) {
        chart.options.plugins.legend.labels.color = colors.textColor;
      }
      chart.update();
    });
  }

  // =========================================================================
  // Prediction History (SQLite)
  // =========================================================================
  async function loadHistory(search = "") {
    elements.historyLoading.classList.remove("hidden");
    elements.historyEmptyState.classList.add("hidden");

    try {
      const url = search ? `/api/history?search=${encodeURIComponent(search)}` : "/api/history";
      const res = await fetch(url);
      if (!res.ok) throw new Error("Could not fetch history");
      const data = await res.json();

      state.historyRecords = data.history || [];
      renderHistoryTable(state.historyRecords);
      elements.historyRecordCount.textContent = `${data.total} total records recorded`;
    } catch (err) {
      console.error("Failed to load history:", err);
      showToast("Could not load prediction history", "error");
    } finally {
      elements.historyLoading.classList.add("hidden");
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

      tr.innerHTML = `
        <td>${formattedDate}</td>
        <td class="table-location">${escapeHtml(r.location)}</td>
        <td>${Number(r.total_sqft).toLocaleString("en-IN")} sq ft</td>
        <td>${r.bhk} BHK</td>
        <td>${r.bath} Bath</td>
        <td class="table-price">₹${r.predicted_price_lakhs.toFixed(2)} L</td>
        <td class="table-pps">₹${Number(r.price_per_sqft).toLocaleString("en-IN")}</td>
        <td>
          <div class="table-actions">
            <button class="btn-table-action view-btn" data-id="${r.id}" title="View Details">
              <i data-lucide="eye"></i>
            </button>
            <button class="btn-table-action delete-btn delete" data-id="${r.id}" title="Delete Record">
              <i data-lucide="trash-2"></i>
            </button>
          </div>
        </td>
      `;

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

  // Search History
  let searchDebounceTimer = null;
  elements.historySearchInput.addEventListener("input", (e) => {
    clearTimeout(searchDebounceTimer);
    searchDebounceTimer = setTimeout(() => {
      loadHistory(e.target.value.trim());
    }, 250);
  });

  // Refresh History
  elements.refreshHistoryBtn.addEventListener("click", () => {
    loadHistory(elements.historySearchInput.value.trim());
    showToast("Prediction history refreshed", "info");
  });

  // Export CSV
  elements.exportHistoryBtn.addEventListener("click", () => {
    window.location.href = "/api/history/export";
    showToast("Exporting prediction audit log to CSV...", "info");
  });

  // Clear All History
  elements.clearHistoryBtn.addEventListener("click", () => {
    openConfirmModal(
      "Clear All History",
      "Are you sure you want to permanently clear all prediction logs? This action cannot be undone.",
      async () => {
        try {
          const res = await fetch("/api/history", { method: "DELETE" });
          if (!res.ok) throw new Error("Clear history failed");
          showToast("All prediction history cleared", "success");
          loadHistory();
        } catch (err) {
          console.error("Error clearing history:", err);
          showToast("Failed to clear history records", "error");
        }
      }
    );
  });

  async function deleteHistoryItem(id) {
    try {
      const res = await fetch(`/api/history/${id}`, { method: "DELETE" });
      if (!res.ok) throw new Error("Delete failed");
      showToast("Record successfully deleted", "success");
      loadHistory(elements.historySearchInput.value.trim());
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

    elements.detailsBody.innerHTML = `
      <div class="result-price-box" style="margin-bottom: 1.5rem;">
        <div class="price-primary">
          <span class="rupee-symbol">₹</span>
          <span class="price-digits">${record.predicted_price_lakhs.toFixed(2)}</span>
          <span class="price-suffix">Lakhs</span>
        </div>
        <div class="price-secondary">₹${Number(record.predicted_price_rupees).toLocaleString("en-IN")}</div>
        <div class="price-metric-badge">₹${Number(record.price_per_sqft).toLocaleString("en-IN")} / sq ft</div>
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
          <span class="spec-value">${record.bhk} BHK</span>
        </div>
        <div class="summary-spec">
          <span class="spec-label">Bathrooms</span>
          <span class="spec-value">${record.bath} Bath</span>
        </div>
      </div>
      <div class="model-metadata-card">
        <div class="metadata-col">
          <span class="meta-label">Model Engine</span>
          <span class="meta-val">${escapeHtml(record.model_name)}</span>
        </div>
        <div class="metadata-col">
          <span class="meta-label">Test Evaluation R²</span>
          <span class="meta-val text-success">77.42%</span>
        </div>
        <div class="metadata-col">
          <span class="meta-label">Record ID</span>
          <span class="meta-val">#${record.id}</span>
        </div>
      </div>
    `;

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
    }
  });

  [elements.confirmModal, elements.detailsModal].forEach((modal) => {
    modal.addEventListener("click", (e) => {
      if (e.target === modal) {
        closeConfirmModal();
        closeDetailsModal();
      }
    });
  });

  // =========================================================================
  // Initialize Application
  // =========================================================================
  checkApiHealth();
  loadLocations();
  loadInsights();
  loadHistory();

  // Initialize Lucide icons
  if (window.lucide) {
    window.lucide.createIcons();
  }
});
