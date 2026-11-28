// FeastForward - simple front-end interactions

document.addEventListener("DOMContentLoaded", function () {
  const toggleBtn = document.getElementById("sidebarToggle");
  const sidebar = document.querySelector(".sidebar");

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", function () {
      sidebar.classList.toggle("open");
    });

    document.addEventListener("click", function (e) {
      if (window.innerWidth <= 991 &&
          sidebar.classList.contains("open") &&
          !sidebar.contains(e.target) &&
          e.target !== toggleBtn) {
        sidebar.classList.remove("open");
      }
    });
  }

  // Auto-dismiss flash alerts after a few seconds
  document.querySelectorAll(".flash-stack .alert").forEach(function (alertEl) {
    setTimeout(function () {
      if (window.bootstrap) {
        const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
        bsAlert.close();
      }
    }, 6000);
  });
});
