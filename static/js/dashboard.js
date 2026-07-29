/* ==========================================================================
   dashboard.js — Apply Pass form client-side helpers
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  const applyForm = document.getElementById("applyForm");
  if (!applyForm) return;

  const MAX_SIZE_MB = 5;

  applyForm.querySelectorAll('input[type="file"]').forEach((input) => {
    input.addEventListener("change", () => {
      const file = input.files[0];
      if (!file) return;

      const sizeMB = file.size / (1024 * 1024);
      if (sizeMB > MAX_SIZE_MB) {
        showToast(`"${file.name}" exceeds the ${MAX_SIZE_MB}MB limit.`, "danger");
        input.value = "";
        return;
      }

      const allowed = ["image/png", "image/jpeg", "application/pdf"];
      if (!allowed.includes(file.type)) {
        showToast(`"${file.name}" has an unsupported file type.`, "danger");
        input.value = "";
      }
    });
  });

  applyForm.addEventListener("submit", () => {
    const submitBtn = document.getElementById("submitBtn");
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.innerHTML = '<i class="bi bi-hourglass-split"></i> Submitting...';
    }
  });
});
