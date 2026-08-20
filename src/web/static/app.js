document.addEventListener("DOMContentLoaded", () => {
    // ----------------------------------------------------
    // Tab Switching Logic
    // ----------------------------------------------------
    const tabs = document.querySelectorAll(".tab-btn");
    const contents = document.querySelectorAll(".tab-content");

    tabs.forEach(tab => {
        tab.addEventListener("click", () => {
            const target = tab.getAttribute("data-tab");

            tabs.forEach(t => t.classList.remove("active"));
            contents.forEach(c => c.classList.remove("active"));

            tab.classList.add("active");
            document.getElementById(target).classList.add("active");
        });
    });

    // ----------------------------------------------------
    // Pre-populate Sandbox Code Sample
    // ----------------------------------------------------
    const sandboxCodeTextarea = document.getElementById("sandbox-code");
    if (sandboxCodeTextarea) {
        sandboxCodeTextarea.value = `# Inductive Grammar Rule Playroom
import pynini
from pynini.lib import pynutil

# Define FST verbalization mappings
cardinals_map = pynini.string_map([
    ("1", "एक"),
    ("2", "दो"),
    ("3", "तीन"),
    ("4", "चार"),
    ("5", "पाँच"),
    ("10", "दस")
])

# Export transducer for the sandbox compiler
transducer = cardinals_map
`;
    }

    // ----------------------------------------------------
    // Initialization: Load Languages & Dataset Statistics
    // ----------------------------------------------------
    let languages = [];
    const langSelect = document.getElementById("lang-select");

    async function initApp() {
        try {
            // Load Languages
            const langRes = await fetch("/api/languages");
            languages = await langRes.json();
            
            if (langSelect) {
                langSelect.innerHTML = "";
                languages.forEach(l => {
                    const option = document.createElement("option");
                    option.value = l.code;
                    option.textContent = `${l.name} (${l.code}-${l.country}) [${l.script}]`;
                    if (l.code === "hi") option.selected = true;
                    langSelect.appendChild(option);
                });
            }
        } catch (e) {
            console.error("Failed to load languages:", e);
            if (langSelect) {
                langSelect.innerHTML = '<option value="hi" selected>Hindi (hi-IN) [DEVANAGARI]</option>';
            }
        }

        try {
            const llmRes = await fetch("/api/llm/status");
            const llm = await llmRes.json();
            const badge = document.getElementById("llm-status-badge");
            if (badge) {
                badge.textContent = llm.ollama_available ? `Ollama: ${llm.model}` : "Fallback mode";
                badge.className = llm.ollama_available ? "badge" : "badge secondary";
            }
        } catch (e) {
            console.error("Failed to load LLM status:", e);
        }

        // Load Dataset Statistics
        try {
            const statsRes = await fetch("/api/stats");
            const stats = await statsRes.json();
            renderStats(stats);
        } catch (e) {
            console.error("Failed to load dataset statistics:", e);
        }
    }

    // Render Stats
    function renderStats(stats) {
        // Sample counts
        document.getElementById("stat-train-count").textContent = stats.sample_counts?.train?.toLocaleString() || "-";
        document.getElementById("stat-val-count").textContent = stats.sample_counts?.validation?.toLocaleString() || "-";
        document.getElementById("stat-test-count").textContent = stats.sample_counts?.test?.toLocaleString() || "-";
        
        const total = (stats.sample_counts?.train || 0) + (stats.sample_counts?.validation || 0) + (stats.sample_counts?.test || 0);
        document.getElementById("stat-total-count").textContent = total.toLocaleString() || "-";

        // Category distribution bars
        const nswList = document.getElementById("nsw-dist-list");
        if (nswList && stats.entity_distribution) {
            nswList.innerHTML = "";
            const totalEntities = Object.values(stats.entity_distribution).reduce((a, b) => a + b, 0);
            
            Object.entries(stats.entity_distribution).forEach(([cat, val]) => {
                const percentage = totalEntities > 0 ? ((val / totalEntities) * 100).toFixed(1) : 0;
                
                const wrapper = document.createElement("div");
                wrapper.className = "dist-bar-wrapper";
                wrapper.innerHTML = `
                    <div class="dist-bar-labels">
                        <span class="dist-cat-name">${cat}</span>
                        <span class="dist-cat-val">${val.toLocaleString()} (${percentage}%)</span>
                    </div>
                    <div class="dist-bar-bg">
                        <div class="dist-bar-fill" style="width: ${percentage}%"></div>
                    </div>
                `;
                nswList.appendChild(wrapper);
            });
        }

        // Missing tags
        const missingContainer = document.getElementById("missing-categories-container");
        if (missingContainer && stats.missing_categories) {
            missingContainer.innerHTML = "";
            stats.missing_categories.forEach(cat => {
                const tag = document.createElement("span");
                tag.className = "tag-pill";
                tag.textContent = cat;
                missingContainer.appendChild(tag);
            });
        }
    }

    // ----------------------------------------------------
    // Normalizer Actions
    // ----------------------------------------------------
    const normalizeBtn = document.getElementById("normalize-btn");
    const textInput = document.getElementById("text-input");
    const normalizedResult = document.getElementById("normalized-result");
    const traceContainer = document.getElementById("pipeline-trace-container");
    const traceBadge = document.getElementById("trace-badge");

    async function triggerNormalization() {
        const text = textInput.value.trim();
        const language = langSelect.value;

        if (!text) {
            alert("Please input some text to normalize.");
            return;
        }

        // Set Loading
        normalizeBtn.disabled = true;
        normalizeBtn.querySelector(".spinner").classList.remove("hidden");
        normalizedResult.innerHTML = '<span class="result-placeholder">Processing Neural-Symbolic transduction...</span>';
        
        try {
            const res = await fetch("/api/normalize", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ text, language })
            });
            const data = await res.json();
            
            // Output
            normalizedResult.innerHTML = `<span class="result-success">${data.normalized_text}</span>`;
            
            // Trace
            renderTrace(data.trace);
        } catch (e) {
            normalizedResult.innerHTML = `<span class="result-placeholder" style="color:var(--error)">Failed to connect to backend server.</span>`;
            console.error(e);
        } finally {
            normalizeBtn.disabled = false;
            normalizeBtn.querySelector(".spinner").classList.add("hidden");
        }
    }

    if (normalizeBtn) {
        normalizeBtn.addEventListener("click", triggerNormalization);
    }

    // Visual Render Trace Steps
    function renderTrace(trace) {
        if (!traceContainer) return;
        traceContainer.innerHTML = "";
        traceContainer.className = "trace-flow";
        
        traceBadge.classList.remove("hidden");
        traceBadge.textContent = `${trace.length} Tokens`;

        trace.forEach((step, idx) => {
            const stepDiv = document.createElement("div");
            stepDiv.className = "trace-step";
            
            let innerHtml = "";
            const isNsw = step.is_nsw;
            
            if (isNsw) {
                // NSW Entity matched
                innerHtml = `
                    <div class="trace-step-header">
                        <span class="trace-step-title">
                            <span class="pulse-indicator" style="background-color: var(--accent-light);"></span>
                            NSW Token Segment #${idx + 1}: "${step.raw}"
                        </span>
                        <span class="badge" style="background: rgba(138,43,226,0.15); border-color: var(--accent-primary);">${step.entity_class}</span>
                    </div>
                    <div class="trace-step-body" style="color: var(--accent-light); font-size:1.1rem;">
                        ➔ "${step.normalized}"
                    </div>
                    <div class="attributes-list">
                        <div class="attr-row">
                            <span class="attr-key">Extraction Rule:</span>
                            <span class="attr-val" style="color:var(--success)">${step.entity_class} Parser Contract matched</span>
                        </div>
                `;

                // Attributes
                if (step.attributes) {
                    Object.entries(step.attributes).forEach(([k, v]) => {
                        if (k === "morphosyntax_context" && typeof v === "object") {
                            innerHtml += `
                                <div class="attr-row">
                                    <span class="attr-key">morphosyntax:</span>
                                    <span class="attr-val">${JSON.stringify(v)}</span>
                                </div>
                            `;
                        } else {
                            innerHtml += `
                                <div class="attr-row">
                                    <span class="attr-key">${k}:</span>
                                    <span class="attr-val">${v}</span>
                                </div>
                            `;
                        }
                    });
                }
                
                innerHtml += `</div>`;
            } else {
                // Normal Plain text or punctuation
                const isPunct = step.tokens_involved[0]?.script_type === "PUNCTUATION";
                innerHtml = `
                    <div class="trace-step-header">
                        <span class="trace-step-title">
                            Token Segment #${idx + 1}: "${step.raw}"
                        </span>
                        <span class="badge secondary">${isPunct ? "PUNCTUATION" : "PLAIN_TEXT"}</span>
                    </div>
                    <div class="trace-step-body" style="opacity: 0.85;">
                        ➔ "${step.normalized}"
                    </div>
                `;
            }
            
            // Add contextual analysis trigger values if present
            if (step.features && isNsw) {
                innerHtml += `
                    <div style="margin-top: 0.5rem; border-top: 1px solid rgba(255,255,255,0.03); padding-top: 0.4rem;">
                        <span style="font-size:0.75rem; color:var(--text-secondary); font-weight:600; text-transform:uppercase;">Extracted Context Features:</span>
                        <div class="feature-checklist" style="margin-top: 0.25rem;">
                `;
                Object.entries(step.features).forEach(([feat, val]) => {
                    innerHtml += `
                        <div class="feature-item ${val ? 'active' : 'inactive'}">
                            <span class="feature-icon">${val ? '✓' : '✗'}</span>
                            <span>${feat.replace("has_", "").replace("is_", "")}</span>
                        </div>
                    `;
                });
                innerHtml += `
                        </div>
                    </div>
                `;
            }

            stepDiv.innerHTML = innerHtml;
            traceContainer.appendChild(stepDiv);
        });
    }

    // Quick Sample Tags handler
    const sampleTags = document.querySelectorAll(".sample-tag");
    sampleTags.forEach(tag => {
        tag.addEventListener("click", () => {
            const text = tag.getAttribute("data-text");
            const lang = tag.getAttribute("data-lang");

            textInput.value = text;
            if (langSelect) {
                langSelect.value = lang;
            }
            
            triggerNormalization();
            
            // Auto switch to normalizer tab if not there
            tabs[0].click();
        });
    });

    // ----------------------------------------------------
    // Subprocess Test Suite Runner Actions
    // ----------------------------------------------------
    const runTestsBtn = document.getElementById("run-tests-btn");
    const testConsole = document.getElementById("test-console-output");
    const testStatusBadge = document.getElementById("test-status-badge");

    if (runTestsBtn) {
        runTestsBtn.addEventListener("click", async () => {
            // Set loading state
            runTestsBtn.disabled = true;
            runTestsBtn.querySelector(".spinner").classList.remove("hidden");
            
            testStatusBadge.textContent = "Running...";
            testStatusBadge.className = "terminal-status running";
            testConsole.innerHTML = "Executing PyTest engine inside 'tts_env' conda sandbox...\n$ pytest tests/ -v\n\n[SPAWNING SUBPROCESS]... Please wait (takes 5-15s)";

            try {
                const res = await fetch("/api/run-tests", { method: "POST" });
                const data = await res.json();
                
                // Display stdout console
                testConsole.textContent = data.stdout || data.stderr || "No stdout output returned.";
                
                if (data.success) {
                    testStatusBadge.textContent = `Passed (${data.passed} tests)`;
                    testStatusBadge.className = "terminal-status passed";
                    testConsole.innerHTML += `\n\n💡 Interpretation of Results:\nAll ${data.passed} verification suites executed successfully. Includes:\n - Unit tests asserting tokenizations and contextual logic\n - Transducer compilation rules verifying word expansion targets\n - Fuzzing suites evaluating against infinite recursion`;
                } else {
                    testStatusBadge.textContent = `Failed`;
                    testStatusBadge.className = "terminal-status failed";
                }
            } catch (e) {
                testConsole.textContent = `Error launching test suite: ${e}`;
                testStatusBadge.textContent = "Error";
                testStatusBadge.className = "terminal-status failed";
            } finally {
                runTestsBtn.disabled = false;
                runTestsBtn.querySelector(".spinner").classList.add("hidden");
            }
        });
    }

    // ----------------------------------------------------
    // Sandbox Playground Actions
    // ----------------------------------------------------
    const runSandboxBtn = document.getElementById("run-sandbox-btn");
    const sandboxStatusBadge = document.getElementById("sandbox-status-badge");
    const sandboxNumStates = document.getElementById("sandbox-num-states");
    const sandboxStartState = document.getElementById("sandbox-start-state");
    const assertionEmpty = document.getElementById("assertion-empty");
    const assertionEpsilon = document.getElementById("assertion-epsilon");
    const assertionFuzz = document.getElementById("assertion-fuzz");
    const sandboxTransductionResult = document.getElementById("sandbox-transduction-result");
    const sandboxTestInput = document.getElementById("sandbox-test-input");

    if (runSandboxBtn) {
        runSandboxBtn.addEventListener("click", async () => {
            const code = sandboxCodeTextarea.value;
            const test_input = sandboxTestInput.value.trim();

            if (!code) {
                alert("Please write some FST Python code first.");
                return;
            }

            // Loading
            runSandboxBtn.disabled = true;
            runSandboxBtn.querySelector(".spinner").classList.remove("hidden");
            sandboxStatusBadge.textContent = "Compiling...";
            sandboxStatusBadge.className = "badge secondary";

            try {
                const res = await fetch("/api/sandbox", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ code, test_input })
                });
                const data = await res.json();

                if (data.success) {
                    sandboxStatusBadge.textContent = "Success";
                    sandboxStatusBadge.className = "badge";
                    sandboxStatusBadge.style.background = "rgba(16, 185, 129, 0.15)";
                    sandboxStatusBadge.style.color = "var(--success)";
                    sandboxStatusBadge.style.borderColor = "var(--success)";

                    sandboxNumStates.textContent = data.metrics.num_states;
                    sandboxStartState.textContent = data.metrics.start_state;

                    // Assertions check
                    assertionEmpty.textContent = data.checks.empty_graph_check;
                    assertionEmpty.style.color = data.checks.empty_graph_check.startsWith("PASSED") ? "var(--success)" : "var(--error)";

                    assertionEpsilon.textContent = data.checks.epsilon_cycle_check;
                    assertionEpsilon.style.color = data.checks.epsilon_cycle_check.startsWith("PASSED") ? "var(--success)" : "var(--error)";

                    assertionFuzz.textContent = data.checks.fuzz_check;
                    assertionFuzz.style.color = data.checks.fuzz_check.startsWith("Fuzz") ? "var(--success)" : "var(--error)";

                    // Transduction test
                    if (data.transduction) {
                        sandboxTransductionResult.innerHTML = `<span class="result-success">${data.transduction}</span>`;
                    } else {
                        sandboxTransductionResult.innerHTML = `<span class="result-placeholder">Transduction produced an empty/invalid output or wasn't run.</span>`;
                    }
                } else {
                    sandboxStatusBadge.textContent = "Compilation Error";
                    sandboxStatusBadge.className = "badge";
                    sandboxStatusBadge.style.background = "rgba(239, 68, 68, 0.15)";
                    sandboxStatusBadge.style.color = "var(--error)";
                    sandboxStatusBadge.style.borderColor = "var(--error)";

                    sandboxNumStates.textContent = "-";
                    sandboxStartState.textContent = "-";
                    assertionEmpty.textContent = "Execution failed";
                    assertionEmpty.style.color = "var(--error)";
                    assertionEpsilon.textContent = "Execution failed";
                    assertionEpsilon.style.color = "var(--error)";
                    assertionFuzz.textContent = data.status || "Fuzz test not executed due to compile error";
                    assertionFuzz.style.color = "var(--error)";
                    sandboxTransductionResult.innerHTML = `<span class="result-placeholder" style="color:var(--error)">${data.status}</span>`;
                }
            } catch (e) {
                sandboxStatusBadge.textContent = "Network Error";
                sandboxStatusBadge.className = "badge";
                sandboxStatusBadge.style.color = "var(--error)";
                sandboxTransductionResult.innerHTML = `<span class="result-placeholder" style="color:var(--error)">Failed to connect to backend: ${e}</span>`;
            } finally {
                runSandboxBtn.disabled = false;
                runSandboxBtn.querySelector(".spinner").classList.add("hidden");
            }
        });
    }

    const induceBtn = document.getElementById("induce-btn");
    const inductionConstraints = document.getElementById("induction-constraints");
    const inductionCode = document.getElementById("induction-code");
    const inductionValidation = document.getElementById("induction-validation");
    const inductionResultBadge = document.getElementById("induction-result-badge");

    if (induceBtn) {
        induceBtn.addEventListener("click", async () => {
            induceBtn.disabled = true;
            induceBtn.querySelector(".spinner").classList.remove("hidden");
            inductionResultBadge.textContent = "Running...";
            inductionValidation.textContent = "Generating and validating grammar...";
            try {
                const res = await fetch("/api/induce", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        language: langSelect.value,
                        constraints: inductionConstraints.value
                    })
                });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || "Induction request failed");
                inductionCode.textContent = data.code || "No generated code returned.";
                inductionResultBadge.textContent = data.success
                    ? (data.source === "ollama" ? "Validated (Ollama)" : data.source === "ollama_assisted" ? "Validated (Ollama-assisted)" : "Validated (configuration)")
                    : "Rejected";
                inductionValidation.textContent = data.success
                    ? `${data.quality_note} States: ${data.validation.num_states}. Fuzz: ${data.validation.fuzz}`
                    : (data.status || "Validation failed");
            } catch (e) {
                inductionResultBadge.textContent = "Unavailable";
                inductionValidation.textContent = e.message;
            } finally {
                induceBtn.disabled = false;
                induceBtn.querySelector(".spinner").classList.add("hidden");
            }
        });
    }

    // Initialize on page load
    initApp();
});
