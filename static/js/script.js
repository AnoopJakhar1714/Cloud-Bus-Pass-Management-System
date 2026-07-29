/* ==========================================================================
   script.js — Global UI helpers used across every page
   ========================================================================== */

/**
 * Show a lightweight Bootstrap toast notification.
 * @param {string} message
 * @param {'success'|'danger'|'warning'|'info'} type
 */
function showToast(message, type = "info") {
  let container = document.querySelector(".toast-container-custom");
  if (!container) {
    container = document.createElement("div");
    container.className = "toast-container-custom";
    document.body.appendChild(container);
  }

  const toast = document.createElement("div");
  toast.className = `alert alert-${type} glass-alert shadow`;
  toast.style.minWidth = "260px";
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.transition = "opacity 0.4s ease";
    toast.style.opacity = "0";
    setTimeout(() => toast.remove(), 400);
  }, 3500);
}

/** Show a full-screen loading overlay (used during form submissions). */
function showLoader() {
  if (document.querySelector(".loader-overlay")) return;
  const overlay = document.createElement("div");
  overlay.className = "loader-overlay";
  overlay.innerHTML = '<div class="spinner"></div>';
  document.body.appendChild(overlay);
}

function hideLoader() {
  const overlay = document.querySelector(".loader-overlay");
  if (overlay) overlay.remove();
}

/** Auto-dismiss Flask flash alerts after a few seconds. */
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".alert.glass-alert").forEach((alertEl) => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
      bsAlert.close();
    }, 5000);
  });

  // Show a spinner overlay on any form submit that isn't cancelled
  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("submit", (e) => {
      if (!e.defaultPrevented) {
        showLoader();
      }
    });
  });

  // Simple scroll-reveal for elements marked with [data-aos]
  const revealEls = document.querySelectorAll("[data-aos]");
  if ("IntersectionObserver" in window && revealEls.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.style.opacity = "1";
            entry.target.style.transform = "translateY(0)";
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.15 }
    );
    revealEls.forEach((el) => {
      el.style.opacity = "0";
      el.style.transform = "translateY(24px)";
      el.style.transition = "opacity 0.6s ease, transform 0.6s ease";
      observer.observe(el);
    });
  }

  // Phone number input: digits only
  document.querySelectorAll('input[type="tel"]').forEach((input) => {
    input.addEventListener("input", () => {
      input.value = input.value.replace(/\D/g, "").slice(0, 10);
    });
  });
});
