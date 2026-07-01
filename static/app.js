const legalResultEl = document.getElementById("legalResult");
const loanResultEl = document.getElementById("loanResult");
const finalResultEl = document.getElementById("finalResult");
const module1Form = document.getElementById("module1Form");
const module2Form = document.getElementById("module2Form");
const module2Submit = document.getElementById("module2Submit");
const navButtons = document.querySelectorAll(".nav-btn");
const optionButtons = document.querySelectorAll(".option-btn");
const modulePanes = document.querySelectorAll(".module-pane");

let module1Context = null;

function badgeClass(value) {
  const key = String(value).toLowerCase().replace(/\s+/g, "-");
  if (["safe", "risk", "avoid", "eligible", "conditional", "not-eligible", "real", "fake", "suspicious"].includes(key)) {
    return key;
  }
  return "";
}

function listHtml(items) {
  if (!items || !items.length) return "<p>No details.</p>";
  return `<ul>${items.map((it) => `<li>${it}</li>`).join("")}</ul>`;
}

function activatePane(targetId) {
  modulePanes.forEach((pane) => {
    pane.classList.toggle("active-pane", pane.id === targetId);
  });
  navButtons.forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.target === targetId);
  });
}

navButtons.forEach((btn) => {
  btn.addEventListener("click", () => activatePane(btn.dataset.target));
});
optionButtons.forEach((btn) => {
  btn.addEventListener("click", () => activatePane(btn.dataset.target));
});

module1Form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const files = document.getElementById("documentFiles").files;
  const formData = new FormData();
  Array.from(files).forEach((file) => formData.append("documents", file));

  legalResultEl.textContent = "Checking Module 1...";
  loanResultEl.textContent = "Waiting for Module 1.";
  finalResultEl.textContent = "Waiting for Module 2.";
  module2Submit.disabled = true;
  module1Context = null;

  try {
    if (!files.length) {
      throw new Error("Please upload at least one document.");
    }

    const response = await fetch("/api/module1", {
      method: "POST",
      body: formData,
    });
    if (!response.ok) throw new Error("Module 1 request failed");

    const data = await response.json();
    const legal = data.legal;
    const warningHtml = legal.warning_message
      ? `<div class="alert warning"><strong>${legal.warning_message}</strong></div>`
      : "";

    legalResultEl.innerHTML = `
      ${warningHtml}
      <p><strong>Document Status:</strong> <span class="badge ${badgeClass(legal.document_status)}">${legal.document_status}</span></p>
      <p><strong>Legal Level:</strong> <span class="badge ${badgeClass(legal.level)}">${legal.level}</span></p>
      <p><strong>AI Trust Score:</strong> ${Number(legal.ai_score).toFixed(1)}%</p>
      <p><strong>OCR Availability:</strong> ${legal.ocr_available ? "Available" : "Not available"}</p>
      <p><strong>Stamp Symbol Check:</strong> ${legal.stamp_symbol_detected ? "Detected" : "Not detected (Rejected)"}</p>
    `;

    module1Context = {
      applicant_name: data.context.applicant_name,
      property_id: data.context.property_id,
      legal_level: legal.level,
      legal_document_status: legal.document_status,
    };

    if (data.can_proceed_module2) {
      module2Submit.disabled = false;
      loanResultEl.textContent = "Module 1 is Safe. Module 2 unlocked.";
      activatePane("module2Pane");
    } else {
      loanResultEl.textContent = "Module 1 is not Safe. Fix legal risks before Module 2.";
      finalResultEl.textContent = "Final decision pending because Module 2 is locked.";
      activatePane("module1Pane");
    }
  } catch (error) {
    legalResultEl.textContent = error.message || "Could not evaluate Module 1.";
    loanResultEl.textContent = "Module 2 remains locked.";
  }
});

module2Form.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (!module1Context || module1Context.legal_level !== "Safe") {
    loanResultEl.textContent = "Run Module 1 and get Safe result first.";
    return;
  }

  const payload = {
    ...module1Context,
    annual_income: Number(document.getElementById("annualIncome").value),
    loan_required: Number(document.getElementById("loanRequired").value),
    cibil_score: Number(document.getElementById("cibilScore").value),
    tenure_years: Number(document.getElementById("tenureYears").value),
  };

  loanResultEl.textContent = "Checking Module 2...";
  finalResultEl.textContent = "Calculating final module...";

  try {
    const response = await fetch("/api/module2", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) throw new Error("Module 2 request failed");

    const data = await response.json();

    loanResultEl.innerHTML = `
      <p><strong>Eligibility:</strong> <span class="badge ${badgeClass(data.loan.eligibility)}">${data.loan.eligibility}</span></p>
      <p><strong>Interest Rate:</strong> ${Number(data.loan.interest_rate).toFixed(2)}%</p>
      <p><strong>Estimated EMI:</strong> ${Number(data.loan.emi).toLocaleString(undefined, { maximumFractionDigits: 2 })}</p>
      ${listHtml(data.loan.reasons)}
    `;

    finalResultEl.innerHTML = `
      <p><strong>Final Result:</strong> <span class="badge ${badgeClass(data.final.level)}">${data.final.level}</span></p>
      <p><strong>Explanation:</strong> ${data.final.explanation}</p>
    `;

    activatePane("finalPane");
  } catch (error) {
    loanResultEl.textContent = "Could not evaluate Module 2.";
    finalResultEl.textContent = "Final module failed.";
  }
});
