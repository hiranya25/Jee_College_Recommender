(() => {
  const form = document.getElementById("rec-form");
  const errorBanner = document.getElementById("error-banner");
  const submitBtn = document.getElementById("submit-btn");

  // --- Gender pill toggling ---
  const genderPills = document.querySelectorAll(".gender-pill");
  function refreshGenderPills() {
    genderPills.forEach((pill) => {
      const input = pill.querySelector("input");
      pill.classList.toggle("checked", input.checked);
    });
  }
  genderPills.forEach((pill) => {
    pill.addEventListener("click", () => {
      pill.querySelector("input").checked = true;
      refreshGenderPills();
    });
  });
  refreshGenderPills();

  // --- Interest checkbox cards ---
  const interestCards = document.querySelectorAll("#interests-grid .check-card");
  interestCards.forEach((card) => {
    card.addEventListener("click", (e) => {
      e.preventDefault();
      const input = card.querySelector("input");
      input.checked = !input.checked;
      card.classList.toggle("checked", input.checked);
    });
  });

  function showError(message) {
    errorBanner.textContent = message;
    errorBanner.classList.add("show");
    errorBanner.scrollIntoView({ behavior: "smooth", block: "center" });
  }
  function clearError() {
    errorBanner.classList.remove("show");
    errorBanner.textContent = "";
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();

    const advancedRaw = document.getElementById("jee_advanced_rank").value.trim();
    const mainRaw = document.getElementById("jee_main_rank").value.trim();

    if (!advancedRaw && !mainRaw) {
      showError("Enter at least one rank — JEE Advanced, JEE Main, or both.");
      return;
    }

    const interests = Array.from(
      document.querySelectorAll('#interests-grid input[name="interests"]:checked')
    ).map((el) => el.value);

    const profile = {
      jee_advanced_rank: advancedRaw ? parseInt(advancedRaw, 10) : null,
      jee_main_rank: mainRaw ? parseInt(mainRaw, 10) : null,
      gender: document.querySelector('input[name="gender"]:checked').value,
      home_state: document.getElementById("home_state").value || null,
      career_goal: document.getElementById("career_goal").value,
      interests,
    };

    submitBtn.disabled = true;
    submitBtn.textContent = "Finding your options…";

    try {
      const data = await Api.post("/api/recommendations", { profile, limit: 300 });
      Store.set("rec_results", data.results);
      Store.set("rec_insights", data.insights);
      Store.set("rec_profile", profile);
      window.location.href = "/results";
    } catch (err) {
      submitBtn.disabled = false;
      submitBtn.innerHTML = 'Get my recommendations <svg width="16" height="16" viewBox="0 0 16 16" fill="none"><path d="M3 8h10M9 4l4 4-4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
      showError(err.message || "Something went wrong. Please try again.");
    }
  });
})();
