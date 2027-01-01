/**
 * app.js - Francis Esan CV Documentation & Interactive Survey Platform
 * Full client-side functionality with REST API integration & SQLite backend
 */

document.addEventListener("DOMContentLoaded", () => {
  // -------------------------------------------------------------
  // 1. STATE & CONSTANTS
  // -------------------------------------------------------------
  const API_BASE = window.location.origin.includes("http") ? "" : "http://127.0.0.1:5000";
  let currentRating = 5;
  let activeRoleFilter = "All";

  const ratingDescriptions = {
    1: "1 Star — Needs Improvement",
    2: "2 Stars — Fair / Basic",
    3: "3 Stars — Good & Competent",
    4: "4 Stars — Very Impressive & Strong Skillset",
    5: "5 Stars — Outstanding & Highly Recommended!"
  };

  // -------------------------------------------------------------
  // 2. DOM ELEMENTS
  // -------------------------------------------------------------
  const themeToggle = document.getElementById("themeToggle");
  const mobileToggle = document.getElementById("mobileToggle");
  const navLinks = document.getElementById("navLinks");
  const surveyForm = document.getElementById("surveyForm");
  const submitSurveyBtn = document.getElementById("submitSurveyBtn");
  const surveyStatusMsg = document.getElementById("surveyStatusMsg");
  const ratingPicker = document.getElementById("ratingPicker");
  const ratingLabel = document.getElementById("ratingLabel");
  const surveyRatingInput = document.getElementById("surveyRating");
  const likelihoodSlider = document.getElementById("surveyLikelihood");
  const likelihoodValue = document.getElementById("likelihoodValue");
  const reviewsFeed = document.getElementById("reviewsFeed");
  const roleFilterPills = document.getElementById("roleFilterPills");
  
  // Stats DOM elements
  const totalSurveysCount = document.getElementById("totalSurveysCount");
  const avgRatingScore = document.getElementById("avgRatingScore");
  const recommendRatePct = document.getElementById("recommendRatePct");
  const topSkillName = document.getElementById("topSkillName");

  // Lightbox DOM elements
  const docLightbox = document.getElementById("docLightbox");
  const lightboxImg = document.getElementById("lightboxImg");
  const lightboxTitle = document.getElementById("lightboxTitle");
  const lightboxClose = document.getElementById("lightboxClose");
  const lightboxBackdrop = document.getElementById("lightboxBackdrop");
  const lightboxDownloadBtn = document.getElementById("lightboxDownloadBtn");

  // -------------------------------------------------------------
  // 3. THEME TOGGLE (Dark / Light Mode)
  // -------------------------------------------------------------
  const savedTheme = localStorage.getItem("francis_theme") || "light";
  applyTheme(savedTheme);

  const themeToggleBtns = document.querySelectorAll(".theme-toggle-btn, #themeToggle");
  themeToggleBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      const current = document.body.getAttribute("data-theme") || "light";
      const nextTheme = current === "dark" ? "light" : "dark";
      applyTheme(nextTheme);
      localStorage.setItem("francis_theme", nextTheme);
      showToast(`Switched to ${nextTheme === "dark" ? "Dark" : "Light"} mode`, "info");
    });
  });

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    document.body.setAttribute("data-theme", theme);
    updateThemeIcon(theme);
  }

  function updateThemeIcon(theme) {
    const btns = document.querySelectorAll(".theme-toggle-btn, #themeToggle");
    btns.forEach(btn => {
      const icon = btn.querySelector("i");
      const label = btn.querySelector(".theme-label");
      if (icon) {
        icon.className = theme === "dark" ? "fa-solid fa-sun" : "fa-solid fa-moon";
      }
      if (label) {
        label.textContent = theme === "dark" ? "Light" : "Dark";
      }
      btn.setAttribute("aria-pressed", theme === "light" ? "true" : "false");
      btn.title = theme === "dark" ? "Switch to Light Mode" : "Switch to Dark Mode";
    });
  }

  // -------------------------------------------------------------
  // 4. MOBILE NAVIGATION TOGGLE & SMOOTH SCROLL
  // -------------------------------------------------------------
  if (mobileToggle && navLinks) {
    mobileToggle.addEventListener("click", () => {
      navLinks.classList.toggle("active");
    });

    // Close mobile nav when clicking a link
    navLinks.querySelectorAll("a").forEach(link => {
      link.addEventListener("click", () => {
        navLinks.classList.remove("active");
      });
    });
  }

  // -------------------------------------------------------------
  // 5. STAR RATING PICKER LOGIC
  // -------------------------------------------------------------
  if (ratingPicker) {
    const starBtns = ratingPicker.querySelectorAll(".star-btn");

    function setRating(val) {
      currentRating = parseInt(val, 10);
      surveyRatingInput.value = currentRating;
      ratingLabel.textContent = ratingDescriptions[currentRating] || `${currentRating} Stars`;

      starBtns.forEach(btn => {
        const btnVal = parseInt(btn.getAttribute("data-val"), 10);
        if (btnVal <= currentRating) {
          btn.classList.add("active");
        } else {
          btn.classList.remove("active");
        }
      });
    }

    starBtns.forEach(btn => {
      btn.addEventListener("click", () => {
        const val = btn.getAttribute("data-val");
        setRating(val);
      });

      btn.addEventListener("mouseenter", () => {
        const val = parseInt(btn.getAttribute("data-val"), 10);
        starBtns.forEach(b => {
          const bVal = parseInt(b.getAttribute("data-val"), 10);
          if (bVal <= val) {
            b.classList.add("hover");
          } else {
            b.classList.remove("hover");
          }
        });
        ratingLabel.textContent = ratingDescriptions[val] || `${val} Stars`;
      });

      btn.addEventListener("mouseleave", () => {
        starBtns.forEach(b => b.classList.remove("hover"));
        ratingLabel.textContent = ratingDescriptions[currentRating] || `${currentRating} Stars`;
      });
    });

    setRating(5);
  }

  // -------------------------------------------------------------
  // 6. SKILL CHECKBOXES & SLIDER UI
  // -------------------------------------------------------------
  const skillPills = document.querySelectorAll(".skill-checkbox-pill");
  skillPills.forEach(pill => {
    const checkbox = pill.querySelector("input[type='checkbox']");
    if (checkbox) {
      checkbox.addEventListener("change", () => {
        if (checkbox.checked) {
          pill.classList.add("active");
        } else {
          pill.classList.remove("active");
        }
      });
    }
  });

  if (likelihoodSlider && likelihoodValue) {
    likelihoodSlider.addEventListener("input", (e) => {
      likelihoodValue.textContent = e.target.value;
    });
  }

  // -------------------------------------------------------------
  // 7. FETCH & RENDER SURVEYS + STATS FROM BACKEND (SQLite)
  // -------------------------------------------------------------
  async function loadSurveysAndStats(role = "All") {
    try {
      const url = role && role !== "All" 
        ? `${API_BASE}/api/surveys?role=${encodeURIComponent(role)}` 
        : `${API_BASE}/api/surveys`;

      const res = await fetch(url);
      if (!res.ok) throw new Error("Network response was not ok");
      
      const json = await res.json();
      if (json.success) {
        renderStats(json.stats);
        renderReviews(json.surveys);
      }
    } catch (err) {
      console.warn("Could not fetch surveys from backend, using fallback data:", err);
      // Fallback display if viewing file:// directly without backend running
      renderStatsFallback();
    }
  }

  function renderStats(stats) {
    if (!stats) return;

    if (totalSurveysCount) totalSurveysCount.textContent = stats.total_surveys || 0;
    if (avgRatingScore) avgRatingScore.textContent = (stats.average_rating || 5.0).toFixed(1);
    if (recommendRatePct) recommendRatePct.textContent = `${stats.recommendation_rate || 100}%`;
    
    if (topSkillName) {
      if (stats.top_skills && stats.top_skills.length > 0) {
        topSkillName.textContent = stats.top_skills[0].name.replace(" & Modern Layouts", "").replace(" & Semantic Markup", "");
      } else {
        topSkillName.textContent = "Front-End Dev";
      }
    }
  }

  function renderStatsFallback() {
    if (totalSurveysCount) totalSurveysCount.textContent = "3+";
    if (avgRatingScore) avgRatingScore.textContent = "5.0";
    if (recommendRatePct) recommendRatePct.textContent = "100%";
    if (topSkillName) topSkillName.textContent = "Front-End Dev";
  }

  function renderReviews(surveys) {
    if (!reviewsFeed) return;

    if (!surveys || surveys.length === 0) {
      reviewsFeed.innerHTML = `
        <div class="loading-placeholder">
          <i class="fa-solid fa-clipboard-question" style="font-size: 2.5rem; margin-bottom: 12px; color: var(--accent-primary);"></i>
          <p>No survey endorsements found under this filter category.</p>
        </div>
      `;
      return;
    }

    reviewsFeed.innerHTML = "";

    surveys.forEach(survey => {
      const card = document.createElement("div");
      card.className = "card review-item-card";

      // Star rating HTML
      let starsHtml = "";
      const rating = survey.rating || 5;
      for (let i = 1; i <= 5; i++) {
        starsHtml += i <= rating 
          ? '<i class="fa-solid fa-star"></i>' 
          : '<i class="fa-regular fa-star" style="opacity: 0.3;"></i>';
      }

      // Endorsed skills HTML
      let skillsHtml = "";
      if (Array.isArray(survey.skills_endorsed) && survey.skills_endorsed.length > 0) {
        skillsHtml = survey.skills_endorsed.map(sk => `<span class="review-skill-tag"><i class="fa-solid fa-check"></i> ${escapeHtml(sk)}</span>`).join("");
      }

      const formattedDate = survey.created_at ? survey.created_at.split(" ")[0] : "Recent";
      const orgText = survey.organization ? `• ${escapeHtml(survey.organization)}` : "";

      card.innerHTML = `
        <div class="review-header">
          <div>
            <div class="reviewer-name">${escapeHtml(survey.name)}</div>
            <div class="reviewer-org">${orgText}</div>
          </div>
          <div class="review-rating-stars">${starsHtml}</div>
        </div>

        <div>
          <span class="reviewer-role-badge">${escapeHtml(survey.role || "Reviewer")}</span>
        </div>

        <p class="review-text">"${escapeHtml(survey.message)}"</p>

        ${skillsHtml ? `<div class="review-endorsed-skills">${skillsHtml}</div>` : ""}

        <div class="review-date">
          <i class="fa-regular fa-calendar"></i> ${formattedDate}
        </div>
      `;

      reviewsFeed.appendChild(card);
    });
  }

  // -------------------------------------------------------------
  // 8. ROLE FILTER CONTROLS
  // -------------------------------------------------------------
  if (roleFilterPills) {
    const pills = roleFilterPills.querySelectorAll(".filter-pill");
    pills.forEach(pill => {
      pill.addEventListener("click", () => {
        pills.forEach(p => p.classList.remove("active"));
        pill.classList.add("active");
        activeRoleFilter = pill.getAttribute("data-role");
        loadSurveysAndStats(activeRoleFilter);
      });
    });
  }

  // -------------------------------------------------------------
  // 9. SURVEY SUBMISSION HANDLER
  // -------------------------------------------------------------
  if (surveyForm) {
    surveyForm.addEventListener("submit", async (e) => {
      e.preventDefault();

      // Clear previous error messages
      const nameError = document.getElementById("nameError");
      const emailError = document.getElementById("emailError");
      const messageError = document.getElementById("messageError");
      if (nameError) nameError.textContent = "";
      if (emailError) emailError.textContent = "";
      if (messageError) messageError.textContent = "";
      surveyStatusMsg.style.display = "none";

      const nameVal = document.getElementById("surveyName").value.trim();
      const emailVal = document.getElementById("surveyEmail").value.trim();
      const orgVal = document.getElementById("surveyOrg").value.trim();
      const roleVal = document.getElementById("surveyRole").value;
      const ratingVal = parseInt(surveyRatingInput.value || 5, 10);
      const likelihoodVal = parseInt(likelihoodSlider.value || 10, 10);
      const opportunityVal = document.getElementById("surveyOpportunity").value;
      const messageVal = document.getElementById("surveyMessage").value.trim();

      // Collect checked skills
      const selectedSkills = [];
      const skillCheckboxes = document.querySelectorAll("input[name='skills']:checked");
      skillCheckboxes.forEach(cb => selectedSkills.push(cb.value));

      // Validation
      let isValid = true;
      if (nameVal.length < 2) {
        if (nameError) nameError.textContent = "Please enter your full name (at least 2 characters).";
        isValid = false;
      }

      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      if (!emailRegex.test(emailVal)) {
        if (emailError) emailError.textContent = "Please enter a valid email address.";
        isValid = false;
      }

      if (messageVal.length < 5) {
        if (messageError) messageError.textContent = "Please write a brief feedback message (at least 5 characters).";
        isValid = false;
      }

      if (!isValid) return;

      // Submit payload to backend REST API
      const payload = {
        name: nameVal,
        email: emailVal,
        organization: orgVal,
        role: roleVal,
        rating: ratingVal,
        recommendation_likelihood: likelihoodVal,
        opportunity_type: opportunityVal,
        message: messageVal,
        skills_endorsed: selectedSkills
      };

      // Button loading state
      const btnText = submitSurveyBtn.querySelector(".btn-text");
      const btnLoader = submitSurveyBtn.querySelector(".btn-loader");
      submitSurveyBtn.disabled = true;
      if (btnText) btnText.style.display = "none";
      if (btnLoader) btnLoader.style.display = "inline-block";

      try {
        const response = await fetch(`${API_BASE}/api/surveys`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (response.ok && data.success) {
          // Success State
          surveyStatusMsg.className = "survey-status-msg success";
          surveyStatusMsg.innerHTML = `<i class="fa-solid fa-circle-check"></i> ${escapeHtml(data.message || "Thank you! Your survey feedback and endorsement have been stored in the database.")}`;
          surveyStatusMsg.style.display = "flex";

          showToast("Survey response saved to SQLite database!", "success");

          // Reset form fields
          surveyForm.reset();
          if (ratingPicker) {
            const starBtns = ratingPicker.querySelectorAll(".star-btn");
            starBtns.forEach(b => b.classList.add("active"));
            currentRating = 5;
            surveyRatingInput.value = 5;
            ratingLabel.textContent = ratingDescriptions[5];
          }
          if (likelihoodValue) likelihoodValue.textContent = "10";

          // Reload survey feed and statistics
          await loadSurveysAndStats(activeRoleFilter);

          // Smooth scroll to the reviews feed so user sees their new entry
          setTimeout(() => {
            const feedSection = document.getElementById("analytics");
            if (feedSection) {
              feedSection.scrollIntoView({ behavior: "smooth" });
            }
          }, 800);

        } else {
          surveyStatusMsg.className = "survey-status-msg error";
          surveyStatusMsg.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> ${escapeHtml(data.error || "Submission failed. Please check your fields.")}`;
          surveyStatusMsg.style.display = "flex";
          showToast(data.error || "Failed to submit survey", "error");
        }
      } catch (err) {
        console.error("Survey submission error:", err);
        surveyStatusMsg.className = "survey-status-msg error";
        surveyStatusMsg.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Backend server error. Please ensure the Python Flask backend is running on http://127.0.0.1:5000`;
        surveyStatusMsg.style.display = "flex";
        showToast("Error connecting to database backend", "error");
      } finally {
        submitSurveyBtn.disabled = false;
        if (btnText) btnText.style.display = "inline-flex";
        if (btnLoader) btnLoader.style.display = "none";
      }
    });
  }

  // -------------------------------------------------------------
  // 10. DOCUMENT LIGHTBOX MODAL
  // -------------------------------------------------------------
  const previewButtons = document.querySelectorAll(".preview-btn");
  previewButtons.forEach(btn => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const imgSrc = btn.getAttribute("data-img");
      const title = btn.getAttribute("data-title") || "Document Preview";
      openLightbox(imgSrc, title);
    });
  });

  const docCards = document.querySelectorAll(".doc-card");
  docCards.forEach(card => {
    const previewSrc = card.getAttribute("data-preview");
    if (previewSrc) {
      card.addEventListener("click", (e) => {
        // don't trigger if clicked on download button
        if (e.target.closest("a") || e.target.closest("button")) return;
        const title = card.getAttribute("data-title") || "Document Preview";
        openLightbox(previewSrc, title);
      });
    }
  });

  function openLightbox(src, title) {
    if (!docLightbox || !lightboxImg) return;
    lightboxImg.src = src;
    if (lightboxTitle) lightboxTitle.textContent = title;
    if (lightboxDownloadBtn) lightboxDownloadBtn.href = src;
    docLightbox.classList.add("active");
    docLightbox.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";

    // Track document view event
    logAnalyticsEvent("view_document", title);
  }

  function closeLightbox() {
    if (!docLightbox) return;
    docLightbox.classList.remove("active");
    docLightbox.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    if (lightboxImg) lightboxImg.src = "";
  }

  if (lightboxClose) lightboxClose.addEventListener("click", closeLightbox);
  if (lightboxBackdrop) lightboxBackdrop.addEventListener("click", closeLightbox);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && docLightbox && docLightbox.classList.contains("active")) {
      closeLightbox();
    }
  });

  // -------------------------------------------------------------
  // 11. DOWNLOAD TRACKING & EVENTS
  // -------------------------------------------------------------
  const downloadBtns = document.querySelectorAll(".download-btn");
  downloadBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      const docName = btn.getAttribute("data-doc") || "CV Document";
      logAnalyticsEvent("download_document", docName);
      showToast(`Opening ${docName}...`, "info");
    });
  });

  async function logAnalyticsEvent(eventType, details) {
    try {
      await fetch(`${API_BASE}/api/events`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ event_type: eventType, details: details })
      });
    } catch (e) {
      // Non-critical, ignore
    }
  }

  // -------------------------------------------------------------
  // 12. TOAST NOTIFICATION UTILITY
  // -------------------------------------------------------------
  function showToast(message, type = "info") {
    const container = document.getElementById("toastContainer");
    if (!container) return;

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;

    let icon = "fa-circle-info";
    if (type === "success") icon = "fa-circle-check";
    if (type === "error") icon = "fa-circle-exclamation";

    toast.innerHTML = `<i class="fa-solid ${icon}"></i> <span>${escapeHtml(message)}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transform = "translateX(50px)";
      toast.style.transition = "all 0.3s ease";
      setTimeout(() => toast.remove(), 300);
    }, 3500);
  }

  // Helper to sanitize URLs before placing in href
  function safeHref(rawUrl) {
    if (!rawUrl) return "#";
    const trimmed = String(rawUrl).trim();
    if (trimmed.startsWith("/") && !trimmed.startsWith("//")) return trimmed;
    if (/^https?:\/\//i.test(trimmed)) return trimmed;
    return "#";
  }

  // Helper to escape HTML tags to prevent XSS
  function escapeHtml(str) {
    if (!str) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  // -------------------------------------------------------------
  // 13. PUBLISHED LINKS & ADMIN PORTAL
  // -------------------------------------------------------------
  let adminToken = sessionStorage.getItem("francis_admin_token") || "";
  let activeLinkCategory = "All";

  const linksFeed = document.getElementById("linksFeed");
  const linkCategoryPills = document.getElementById("linkCategoryPills");
  const openAdminBtn = document.getElementById("openAdminBtn");
  const postLinkPromptBtn = document.getElementById("postLinkPromptBtn");
  const footerAdminBtn = document.getElementById("footerAdminBtn");

  const adminModal = document.getElementById("adminModal");
  const adminBackdrop = document.getElementById("adminBackdrop");
  const adminCloseBtn = document.getElementById("adminCloseBtn");
  const adminLoginView = document.getElementById("adminLoginView");
  const adminDashboardView = document.getElementById("adminDashboardView");
  const adminLoginForm = document.getElementById("adminLoginForm");
  const adminPinInput = document.getElementById("adminPin");
  const adminLoginError = document.getElementById("adminLoginError");
  const adminLoginBtn = document.getElementById("adminLoginBtn");
  const adminLogoutBtn = document.getElementById("adminLogoutBtn");

  const tabBtnPost = document.getElementById("tabBtnPost");
  const tabBtnManage = document.getElementById("tabBtnManage");
  const tabBtnSecurity = document.getElementById("tabBtnSecurity");
  const tabPostLink = document.getElementById("tabPostLink");
  const tabManageLinks = document.getElementById("tabManageLinks");
  const tabSecurity = document.getElementById("tabSecurity");
  const changePinForm = document.getElementById("changePinForm");
  const changePinBtn = document.getElementById("changePinBtn");
  const changePinStatus = document.getElementById("changePinStatus");
  const postLinkForm = document.getElementById("postLinkForm");
  const submitLinkBtn = document.getElementById("submitLinkBtn");
  const postLinkStatus = document.getElementById("postLinkStatus");
  const adminLinksTbody = document.getElementById("adminLinksTbody");
  const adminLinksCount = document.getElementById("adminLinksCount");

  // Load published links for visitors
  async function loadPublishedLinks(category = "All") {
    if (!linksFeed) return;
    try {
      const url = category && category !== "All"
        ? `${API_BASE}/api/links?category=${encodeURIComponent(category)}`
        : `${API_BASE}/api/links`;

      const res = await fetch(url);
      if (!res.ok) throw new Error("Failed to load links");
      const data = await res.json();
      if (data.success) {
        renderPublishedLinks(data.links);
      }
    } catch (err) {
      console.warn("Could not load links:", err);
      linksFeed.innerHTML = `
        <div class="loading-placeholder">
          <i class="fa-solid fa-link-slash" style="font-size: 2.5rem; margin-bottom: 12px; color: var(--text-muted);"></i>
          <p>No links currently published or server offline.</p>
        </div>
      `;
    }
  }

  function renderPublishedLinks(links) {
    if (!linksFeed) return;
    if (!links || links.length === 0) {
      linksFeed.innerHTML = `
        <div class="loading-placeholder">
          <i class="fa-solid fa-folder-open" style="font-size: 2.5rem; margin-bottom: 12px; color: var(--accent-cyan);"></i>
          <p>No published links found under this category.</p>
        </div>
      `;
      return;
    }

    linksFeed.innerHTML = "";
    links.forEach(link => {
      const card = document.createElement("div");
      card.className = `card link-item-card ${link.is_pinned ? "is-pinned" : ""}`;

      const pinnedHtml = link.is_pinned 
        ? `<div class="link-pinned-badge"><i class="fa-solid fa-thumbtack"></i> Featured</div>`
        : "";

      const iconClass = link.icon || "fa-solid fa-link";
      const safeLinkUrl = safeHref(link.url);

      card.innerHTML = `
        ${pinnedHtml}
        <div class="link-item-header">
          <div class="link-icon-wrap">
            <i class="${escapeHtml(iconClass)}"></i>
          </div>
          <div class="link-meta">
            <h3 class="link-item-title">${escapeHtml(link.title)}</h3>
            <span class="link-category-pill">${escapeHtml(link.category || "General")}</span>
          </div>
        </div>

        <p class="link-item-desc">${escapeHtml(link.description || "Official resource link published by Francis Esan.")}</p>

        <div class="link-item-footer">
          <a href="${escapeHtml(safeLinkUrl)}" target="_blank" rel="noopener noreferrer" class="link-visit-btn" data-link-id="${link.id}">
            <span>Visit Link</span> <i class="fa-solid fa-arrow-up-right-from-square"></i>
          </a>
          <div class="link-clicks-pill">
            <i class="fa-solid fa-arrow-pointer"></i> <span id="clicks-${link.id}">${link.clicks_count || 0}</span> clicks
          </div>
        </div>
      `;

      // Track clicks
      const visitBtn = card.querySelector(".link-visit-btn");
      if (visitBtn) {
        visitBtn.addEventListener("click", () => {
          trackLinkClick(link.id);
        });
      }

      linksFeed.appendChild(card);
    });
  }

  async function trackLinkClick(linkId) {
    try {
      await fetch(`${API_BASE}/api/links/${linkId}/click`, { method: "POST" });
      const counterSpan = document.getElementById(`clicks-${linkId}`);
      if (counterSpan) {
        counterSpan.textContent = parseInt(counterSpan.textContent || 0, 10) + 1;
      }
    } catch (e) {
      // Non-critical, ignore
    }
  }

  // Filter pills for links
  if (linkCategoryPills) {
    const pills = linkCategoryPills.querySelectorAll(".filter-pill");
    pills.forEach(pill => {
      pill.addEventListener("click", () => {
        pills.forEach(p => p.classList.remove("active"));
        pill.classList.add("active");
        activeLinkCategory = pill.getAttribute("data-category");
        loadPublishedLinks(activeLinkCategory);
      });
    });
  }

  // -------------------------------------------------------------
  // ADMIN MODAL & AUTHENTICATION
  // -------------------------------------------------------------
  function openAdminModal() {
    if (!adminModal) return;
    adminModal.classList.add("active");
    adminModal.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";

    if (adminToken) {
      showAdminDashboard();
    } else {
      showAdminLogin();
    }
  }

  function closeAdminModal() {
    if (!adminModal) return;
    adminModal.classList.remove("active");
    adminModal.setAttribute("aria-hidden", "true");
    document.body.style.overflow = "";
    if (adminLoginError) adminLoginError.textContent = "";
    if (postLinkStatus) postLinkStatus.style.display = "none";
  }

  function showAdminLogin() {
    if (adminLoginView) adminLoginView.style.display = "block";
    if (adminDashboardView) adminDashboardView.style.display = "none";
    if (adminPinInput) {
      adminPinInput.value = "";
      setTimeout(() => adminPinInput.focus(), 150);
    }
  }

  function showAdminDashboard() {
    if (adminLoginView) adminLoginView.style.display = "none";
    if (adminDashboardView) adminDashboardView.style.display = "block";
    switchAdminTab("post-link");
    loadAdminLinksTable();
  }

  if (openAdminBtn) openAdminBtn.addEventListener("click", openAdminModal);
  if (postLinkPromptBtn) postLinkPromptBtn.addEventListener("click", openAdminModal);
  if (footerAdminBtn) footerAdminBtn.addEventListener("click", openAdminModal);
  if (adminCloseBtn) adminCloseBtn.addEventListener("click", closeAdminModal);
  if (adminBackdrop) adminBackdrop.addEventListener("click", closeAdminModal);

  // Admin Login Handler
  if (adminLoginForm) {
    adminLoginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (adminLoginError) adminLoginError.textContent = "";
      const pinVal = adminPinInput.value.trim();

      if (!pinVal) {
        adminLoginError.textContent = "Please enter your Admin PIN.";
        return;
      }

      const btnText = adminLoginBtn.querySelector(".btn-text");
      const btnLoader = adminLoginBtn.querySelector(".btn-loader");
      adminLoginBtn.disabled = true;
      if (btnText) btnText.style.display = "none";
      if (btnLoader) btnLoader.style.display = "inline-block";

      try {
        const res = await fetch(`${API_BASE}/api/admin/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ pin: pinVal })
        });

        const data = await res.json();
        if (res.ok && data.success) {
          adminToken = data.token;
          sessionStorage.setItem("francis_admin_token", adminToken);
          showToast("Admin authenticated successfully!", "success");
          showAdminDashboard();
        } else {
          adminLoginError.textContent = data.error || "Invalid PIN. Access denied.";
          showToast(data.error || "Authentication failed", "error");
        }
      } catch (err) {
        adminLoginError.textContent = "Cannot connect to server.";
        showToast("Error communicating with backend", "error");
      } finally {
        adminLoginBtn.disabled = false;
        if (btnText) btnText.style.display = "inline-flex";
        if (btnLoader) btnLoader.style.display = "none";
      }
    });
  }

  // Admin Logout Handler
  if (adminLogoutBtn) {
    adminLogoutBtn.addEventListener("click", async () => {
      try {
        await fetch(`${API_BASE}/api/admin/logout`, {
          method: "POST",
          headers: { "Authorization": `Bearer ${adminToken}` }
        });
      } catch (e) {
        // Ignore
      }
      adminToken = "";
      sessionStorage.removeItem("francis_admin_token");
      showToast("Logged out of Admin Portal", "info");
      showAdminLogin();
    });
  }

  // Tabs in Admin Dashboard
  function switchAdminTab(tabName) {
    [tabBtnPost, tabBtnManage, tabBtnSecurity].forEach(btn => {
      if (btn) btn.classList.remove("active");
    });
    [tabPostLink, tabManageLinks, tabSecurity].forEach(pane => {
      if (pane) pane.style.display = "none";
    });

    if (tabName === "post-link") {
      if (tabBtnPost) tabBtnPost.classList.add("active");
      if (tabPostLink) tabPostLink.style.display = "block";
    } else if (tabName === "manage-links") {
      if (tabBtnManage) tabBtnManage.classList.add("active");
      if (tabManageLinks) tabManageLinks.style.display = "block";
      loadAdminLinksTable();
    } else if (tabName === "security") {
      if (tabBtnSecurity) tabBtnSecurity.classList.add("active");
      if (tabSecurity) tabSecurity.style.display = "block";
      if (changePinStatus) changePinStatus.style.display = "none";
    }
  }

  if (tabBtnPost) tabBtnPost.addEventListener("click", () => switchAdminTab("post-link"));
  if (tabBtnManage) tabBtnManage.addEventListener("click", () => switchAdminTab("manage-links"));
  if (tabBtnSecurity) tabBtnSecurity.addEventListener("click", () => switchAdminTab("security"));

  // Change Admin PIN Handler
  if (changePinForm) {
    changePinForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (changePinStatus) changePinStatus.style.display = "none";

      const currentPin = document.getElementById("currentAdminPin").value.trim();
      const newPin = document.getElementById("newAdminPin").value.trim();

      const btnText = changePinBtn.querySelector(".btn-text");
      const btnLoader = changePinBtn.querySelector(".btn-loader");
      changePinBtn.disabled = true;
      if (btnText) btnText.style.display = "none";
      if (btnLoader) btnLoader.style.display = "inline-block";

      try {
        const res = await fetch(`${API_BASE}/api/admin/change-pin`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${adminToken}`
          },
          body: JSON.stringify({ current_pin: currentPin, new_pin: newPin })
        });

        const data = await res.json();
        if (res.ok && data.success) {
          changePinStatus.className = "survey-status-msg success";
          changePinStatus.innerHTML = `<i class="fa-solid fa-circle-check"></i> ${escapeHtml(data.message)}`;
          changePinStatus.style.display = "flex";
          changePinForm.reset();
          showToast("Admin PIN updated securely!", "success");
        } else {
          changePinStatus.className = "survey-status-msg error";
          changePinStatus.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> ${escapeHtml(data.error || "Failed to update PIN.")}`;
          changePinStatus.style.display = "flex";
        }
      } catch (err) {
        changePinStatus.className = "survey-status-msg error";
        changePinStatus.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Server connection error.`;
        changePinStatus.style.display = "flex";
      } finally {
        changePinBtn.disabled = false;
        if (btnText) btnText.style.display = "inline-flex";
        if (btnLoader) btnLoader.style.display = "none";
      }
    });
  }

  // Post New Link Handler
  if (postLinkForm) {
    postLinkForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      
      const linkTitleInput = document.getElementById("linkTitle");
      const linkUrlInput = document.getElementById("linkUrl");
      const linkCategoryInput = document.getElementById("linkCategory");
      const linkIconInput = document.getElementById("linkIcon");
      const linkDescriptionInput = document.getElementById("linkDescription");
      const linkIsPinnedInput = document.getElementById("linkIsPinned");

      const linkTitleError = document.getElementById("linkTitleError");
      const linkUrlError = document.getElementById("linkUrlError");
      if (linkTitleError) linkTitleError.textContent = "";
      if (linkUrlError) linkUrlError.textContent = "";
      if (postLinkStatus) postLinkStatus.style.display = "none";

      const title = linkTitleInput.value.trim();
      const url = linkUrlInput.value.trim();
      const category = linkCategoryInput.value;
      const icon = linkIconInput.value;
      const description = linkDescriptionInput.value.trim();
      const isPinned = linkIsPinnedInput.checked;

      let valid = true;
      if (title.length < 2) {
        if (linkTitleError) linkTitleError.textContent = "Title must be at least 2 characters.";
        valid = false;
      }

      if (!url || !(url.startsWith("http://") || url.startsWith("https://") || url.startsWith("/"))) {
        if (linkUrlError) linkUrlError.textContent = "URL must start with https://, http://, or /";
        valid = false;
      }

      if (!valid) return;

      const payload = {
        title: title,
        url: url,
        category: category,
        icon: icon,
        description: description,
        is_pinned: isPinned
      };

      const btnText = submitLinkBtn.querySelector(".btn-text");
      const btnLoader = submitLinkBtn.querySelector(".btn-loader");
      submitLinkBtn.disabled = true;
      if (btnText) btnText.style.display = "none";
      if (btnLoader) btnLoader.style.display = "inline-block";

      try {
        const res = await fetch(`${API_BASE}/api/links`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${adminToken}`
          },
          body: JSON.stringify(payload)
        });

        const data = await res.json();
        if (res.ok && data.success) {
          postLinkStatus.className = "survey-status-msg success";
          postLinkStatus.innerHTML = `<i class="fa-solid fa-circle-check"></i> ${data.message || "Link published successfully to your website!"}`;
          postLinkStatus.style.display = "flex";
          showToast("Link published to your website!", "success");

          postLinkForm.reset();

          // Refresh public links and admin links
          loadPublishedLinks(activeLinkCategory);
          loadAdminLinksTable();

          // Switch to management tab after 1.2s to show newly published link
          setTimeout(() => {
            switchAdminTab("manage-links");
          }, 1200);

        } else {
          postLinkStatus.className = "survey-status-msg error";
          postLinkStatus.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> ${data.error || "Failed to post link."}`;
          postLinkStatus.style.display = "flex";
          showToast(data.error || "Failed to post link", "error");
        }
      } catch (err) {
        postLinkStatus.className = "survey-status-msg error";
        postLinkStatus.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Server connection error.`;
        postLinkStatus.style.display = "flex";
      } finally {
        submitLinkBtn.disabled = false;
        if (btnText) btnText.style.display = "inline-flex";
        if (btnLoader) btnLoader.style.display = "none";
      }
    });
  }

  // Load Admin Links Table
  async function loadAdminLinksTable() {
    if (!adminLinksTbody) return;
    try {
      const res = await fetch(`${API_BASE}/api/links`);
      const data = await res.json();
      if (data.success) {
        const links = data.links || [];
        if (adminLinksCount) adminLinksCount.textContent = links.length;

        if (links.length === 0) {
          adminLinksTbody.innerHTML = `<tr><td colspan="5" style="text-align: center; color: var(--text-muted); padding: 30px;">No links published yet. Use the 'Post New Link' tab to add your first link!</td></tr>`;
          return;
        }

        adminLinksTbody.innerHTML = "";
        links.forEach(link => {
          const tr = document.createElement("tr");
          tr.innerHTML = `
            <td>
              <div class="table-link-title"><i class="${escapeHtml(link.icon || 'fa-solid fa-link')}"></i> ${escapeHtml(link.title)}</div>
              <a href="${escapeHtml(link.url)}" target="_blank" class="table-link-url">${escapeHtml(link.url)}</a>
            </td>
            <td><span class="link-category-pill">${escapeHtml(link.category || 'General')}</span></td>
            <td><strong>${link.clicks_count || 0}</strong></td>
            <td>${link.is_pinned ? '<span style="color: var(--accent-amber); font-weight: 700;"><i class="fa-solid fa-thumbtack"></i> Pinned</span>' : '<span style="color: var(--text-muted);">Standard</span>'}</td>
            <td>
              <button class="btn-delete-link" data-id="${link.id}" title="Delete link">
                <i class="fa-solid fa-trash"></i> Delete
              </button>
            </td>
          `;

          const deleteBtn = tr.querySelector(".btn-delete-link");
          deleteBtn.addEventListener("click", () => {
            deleteAdminLink(link.id, link.title);
          });

          adminLinksTbody.appendChild(tr);
        });
      }
    } catch (err) {
      console.warn("Failed to load admin links table:", err);
    }
  }

  // Delete Link Handler
  async function deleteAdminLink(linkId, title) {
    if (!confirm(`Are you sure you want to delete the link "${title}"?`)) {
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/api/links/${linkId}`, {
        method: "DELETE",
        headers: {
          "Authorization": `Bearer ${adminToken}`
        }
      });

      const data = await res.json();
      if (res.ok && data.success) {
        showToast("Link deleted from website", "success");
        loadAdminLinksTable();
        loadPublishedLinks(activeLinkCategory);
      } else {
        showToast(data.error || "Failed to delete link", "error");
      }
    } catch (err) {
      showToast("Error deleting link", "error");
    }
  }

  // -------------------------------------------------------------
  // 14. GENERATED CV URL SHARING & PROFILE IMAGE FALLBACK
  // -------------------------------------------------------------
  const heroProfileImg = document.getElementById("heroProfileImg");
  if (heroProfileImg) {
    heroProfileImg.addEventListener("error", () => {
      heroProfileImg.src = "https://ui-avatars.com/api/?name=Esan+Adewale+Francis&background=3b82f6&color=fff&size=300";
    }, { once: true });
  }

  const generatedCvUrlInput = document.getElementById("generatedCvUrl");
  const copyCvUrlBtn = document.getElementById("copyCvUrlBtn");
  const openCvUrlBtn = document.getElementById("openCvUrlBtn");
  const shareUrlTypePills = document.getElementById("shareUrlTypePills");
  const securityProtocolBadge = document.getElementById("securityProtocolBadge");

  let shareUrlsData = {
    canonical_https_cv: `${window.location.protocol === "https:" ? window.location.origin : `https://${window.location.hostname || "127.0.0.1"}:5443`}/cv/esan-adewale-francis`,
    direct_pdf_https: `${window.location.protocol === "https:" ? window.location.origin : `https://${window.location.hostname || "127.0.0.1"}:5443`}/resume.pdf`,
    survey_https: `${window.location.protocol === "https:" ? window.location.origin : `https://${window.location.hostname || "127.0.0.1"}:5443`}/#survey-section`
  };
  let activeShareKey = "canonical_https_cv";

  function updateShareUrlDisplay() {
    const selectedUrl = shareUrlsData[activeShareKey] || shareUrlsData.canonical_https_cv;
    if (generatedCvUrlInput) generatedCvUrlInput.value = selectedUrl;
    if (openCvUrlBtn) openCvUrlBtn.href = selectedUrl;
  }

  async function loadShareUrls() {
    if (securityProtocolBadge) {
      if (window.location.protocol === "https:") {
        securityProtocolBadge.innerHTML = `<i class="fa-solid fa-lock"></i> HTTPS Active`;
      } else {
        const httpsTarget = `https://${window.location.hostname || "127.0.0.1"}:5443${window.location.pathname}${window.location.hash}`;
        securityProtocolBadge.innerHTML = `<a href="${escapeHtml(httpsTarget)}" style="color: inherit; text-decoration: underline;"><i class="fa-solid fa-shield-halved"></i> Switch to HTTPS (:5443)</a>`;
      }
    }

    try {
      const res = await fetch(`${API_BASE}/api/cv/share-url`);
      if (res.ok) {
        const json = await res.json();
        if (json.success && json.urls) {
          shareUrlsData = json.urls;
        }
      }
    } catch (e) {
      // Keep fallback generated URLs
    }
    updateShareUrlDisplay();
  }

  if (shareUrlTypePills) {
    const pills = shareUrlTypePills.querySelectorAll(".filter-pill");
    pills.forEach(pill => {
      pill.addEventListener("click", () => {
        pills.forEach(p => p.classList.remove("active"));
        pill.classList.add("active");
        activeShareKey = pill.getAttribute("data-url-type") || "canonical_https_cv";
        updateShareUrlDisplay();
      });
    });
  }

  if (copyCvUrlBtn && generatedCvUrlInput) {
    copyCvUrlBtn.addEventListener("click", async () => {
      const val = generatedCvUrlInput.value;
      try {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(val);
        } else {
          generatedCvUrlInput.select();
          document.execCommand("copy");
        }
        showToast("CV URL copied to clipboard!", "success");
      } catch (err) {
        showToast("Select and copy the URL from the box.", "info");
      }
    });
  }

  // Handle direct /survey URL auto-scroll
  if (window.location.pathname === "/survey") {
    const surveySection = document.getElementById("survey-section");
    if (surveySection) {
      setTimeout(() => surveySection.scrollIntoView({ behavior: "smooth" }), 250);
    }
  }

  // Set current copyright year
  const yearElem = document.getElementById("currentYear");
  if (yearElem) yearElem.textContent = new Date().getFullYear();

  // Initial loads from SQLite database
  loadSurveysAndStats();
  loadPublishedLinks();
  loadShareUrls();
});
