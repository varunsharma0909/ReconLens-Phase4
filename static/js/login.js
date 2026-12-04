"use strict";

document.addEventListener("DOMContentLoaded", () => {
  const field = document.getElementById("password");
  const toggle = document.getElementById("toggle-password");
  if (field && toggle) {
    toggle.addEventListener("click", () => {
      const visible = field.type === "password";
      field.type = visible ? "text" : "password";
      toggle.textContent = visible ? "Hide" : "Show";
      toggle.setAttribute("aria-pressed", String(visible));
      toggle.setAttribute("aria-label", visible ? "Hide password" : "Show password");
    });
  }

  const modes = document.querySelectorAll('input[name="login_role"]');
  const submitText = document.getElementById("login-submit-text");
  const updateMode = () => {
    const chosen = document.querySelector('input[name="login_role"]:checked');
    if (submitText && chosen) {
      submitText.textContent = chosen.value === "admin" ? "Sign in as admin" : "Sign in to dashboard";
    }
  };
  modes.forEach((mode) => mode.addEventListener("change", updateMode));
  updateMode();
});
