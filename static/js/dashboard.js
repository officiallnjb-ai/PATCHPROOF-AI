"use strict";

const $ = (id) => document.getElementById(id);

let lastAnalysis = null;

function makeElement(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = String(text);
    return element;
}

function verificationStatus(issue) {
    const value = issue.verification;
    if (value && typeof value === "object") {
        return String(value.status || "UNVERIFIED").toUpperCase();
    }
    return "UNVERIFIED";
}

function statusClass(status) {
    if (status === "PASS") return "pass";
    if (status === "FAIL") return "fail";
    return "unverified";
}

function formatDate(value) {
    if (!value) return "Date unavailable";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return date.toLocaleString();
}

async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    let data;
    try {
        data = await response.json();
    } catch {
        throw new Error("The server returned an invalid response.");
    }

    if (!response.ok) {
        throw new Error(data.error || data.message || `Request failed (${response.status}).`);
    }

    return data;
}

function renderIssue(issue) {
    const row = makeElement("div", "issue-row");
    const info = makeElement("div", "issue-info");
    const title = makeElement("strong", "", issue.bug_description || "Untitled issue");
    const date = makeElement("small", "", formatDate(issue.created_at));
    const status = verificationStatus(issue);
    const badge = makeElement("span", `status ${statusClass(status)}`, status);
    const openButton = makeElement("button", "issue-open-button", "Open investigation →");

    openButton.type = "button";
    openButton.addEventListener("click", () => openIssue(issue.id));

    info.append(title, date);
    row.append(info, badge, openButton);
    return row;
}

function renderIssueList(container, issues, emptyMessage) {
    container.replaceChildren();

    if (!issues.length) {
        container.append(makeElement("div", "empty-state", emptyMessage));
        return;
    }

    issues.forEach((issue) => {
        container.append(renderIssue(issue));
    });
}

async function loadIssues() {
    const refreshButton = $("refreshButton");
    if (refreshButton) {
        refreshButton.disabled = true;
        refreshButton.textContent = "Loading...";
    }

    try {
        const data = await apiRequest("/issues");
        const issues = Array.isArray(data.issues) ? data.issues : [];

        const counts = {
            PASS: 0,
            FAIL: 0,
            UNVERIFIED: 0
        };

        issues.forEach((issue) => {
            const status = verificationStatus(issue);
            if (Object.prototype.hasOwnProperty.call(counts, status)) {
                counts[status]++;
            } else {
                counts.UNVERIFIED++;
            }
        });

        $("totalIssues").textContent = issues.length;
        $("passedIssues").textContent = counts.PASS;
        $("failedIssues").textContent = counts.FAIL;
        $("unverifiedIssues").textContent = counts.UNVERIFIED;

        renderIssueList($("recentIssues"), issues.slice(0, 5), "No saved investigations yet.");
        renderIssueList($("allIssues"), issues, "No saved investigations yet.");
    } catch (error) {
        $("recentIssues").replaceChildren(
            makeElement("div", "empty-state", `Could not load issues: ${error.message}`)
        );
        $("allIssues").replaceChildren(
            makeElement("div", "empty-state", "Issue history is currently unavailable.")
        );
    } finally {
        if (refreshButton) {
            refreshButton.disabled = false;
            refreshButton.textContent = "↻ Refresh data";
        }
    }
}

function addDetailCard(container, heading, value, code = false, fullWidth = false) {
    const card = makeElement("section", `detail-card${fullWidth ? " full-width" : ""}`);
    card.append(makeElement("h3", "", heading));

    if (code) {
        const pre = makeElement("pre", "detail-code");
        pre.textContent = value || "No source code recorded.";
        card.append(pre);
    } else {
        const paragraph = makeElement("p", "", value);
        card.append(paragraph);
    }

    container.append(card);
}

function displayValue(value) {
    if (value === undefined || value === null) return "No information recorded.";
    if (typeof value === "string") return value;
    return JSON.stringify(value, null, 2);
}

async function openIssue(issueId) {
    const detailSection = $("issueDetail");
    const detailContent = $("issueDetailContent");

    detailContent.replaceChildren(makeElement("div", "empty-state", "Loading investigation..."));

    ["overview", "analyze", "issues"].forEach((id) => {
        const section = $(id);
        if (section) section.hidden = true;
    });

    detailSection.hidden = false;
    window.location.hash = "issueDetail";
    detailSection.scrollIntoView({ behavior: "smooth", block: "start" });

    try {
        const data = await apiRequest(`/issues/${encodeURIComponent(issueId)}`);
        const issue = data.issue;

        if (!issue) throw new Error("The investigation record was not returned.");

        detailContent.replaceChildren();

        const grid = makeElement("div", "issue-detail-grid");

        addDetailCard(grid, "Bug description", issue.bug_description || "Not recorded", false, true);
        addDetailCard(grid, "Original source code", issue.original_code || "", true, true);
        addDetailCard(grid, "Analysis", displayValue(issue.analysis), false, true);
        addDetailCard(grid, "Patch proposal", displayValue(issue.patch));
        addDetailCard(grid, "Regression tests", displayValue(issue.regression));
        addDetailCard(grid, "Verification", displayValue(issue.verification));

        const auditCard = makeElement("section", "detail-card full-width");
        auditCard.append(makeElement("h3", "", "Audit history"));

        const history = Array.isArray(issue.audit_history) ? issue.audit_history : [];

        if (!history.length) {
            auditCard.append(makeElement("p", "", "No audit events recorded."));
        } else {
            history.forEach((entry) => {
                const item = makeElement("div", "audit-entry");
                item.append(
                    makeElement("strong", "", entry.event || "Recorded event"),
                    makeElement("small", "", formatDate(entry.created_at)),
                    makeElement("p", "", displayValue(entry.details))
                );
                auditCard.append(item);
            });
        }

        grid.append(auditCard);
        detailContent.append(grid);
    } catch (error) {
        detailContent.replaceChildren(
            makeElement("div", "empty-state", `Could not open investigation: ${error.message}`)
        );
    }
}

function returnToIssues() {
    $("issueDetail").hidden = true;

    ["overview", "analyze", "issues"].forEach((id) => {
        const section = $(id);
        if (section) section.hidden = false;
    });

    window.location.hash = "issues";
    $("issues").scrollIntoView({ behavior: "smooth", block: "start" });
}

function showAnalysisResult(data) {
    const area = $("analysisMessage");
    area.replaceChildren();

    const card = makeElement("div", "result-card");
    const heading = makeElement("h3", "", "Investigation results");
    const analysis = data.analysis || {};
    const details = analysis.details || {};
    const verification = data.verification || {};
    const patch = data.patch || {};
    const findingsList = Array.isArray(details.findings)
        ? details.findings : [];

    card.append(
        heading,
        makeElement("p", "", analysis.root_cause ||
            "No known issue pattern was detected.")
    );

    const findingsHeading = makeElement("h3", "", "What we found");
    card.append(findingsHeading);

    if (findingsList.length) {
        findingsList.forEach(item => {
            const finding = makeElement("div", "finding-item");
            finding.append(
                makeElement("strong", "", item.rule || "Finding"),
                makeElement("p", "", item.message || "No explanation supplied.")
            );
            if (item.line) {
                finding.append(makeElement("small", "", `Line ${item.line}`));
            }
            card.append(finding);
        });
    } else {
        card.append(makeElement("p", "", "No findings were returned."));
    }

    card.append(makeElement(
        "p", "", `Analysis method: ${analysis.type || details.analysis_type || "Static heuristic"}`
    ));

    const patchHeading = makeElement("h3", "", "Proposed correction");
    card.append(patchHeading);
    card.append(makeElement(
        "p", "", `Patch status: ${patch.status || "NOT_GENERATED"}`
    ));

    if (patch.explanation) {
        card.append(makeElement("p", "", patch.explanation));
    } else if (patch.proposal) {
        card.append(makeElement("p", "", patch.proposal));
    }

    if (typeof patch.diff === "string" && patch.diff) {
        const diff = makeElement("pre", "code-diff");
        diff.textContent = patch.diff;
        card.append(diff);
    }

    const verificationHeading = makeElement("h3", "", "Verification status");
    card.append(
        verificationHeading,
        makeElement("p", "", `${verification.status || "UNVERIFIED"} — ${
            verification.reason || "Execution evidence has not been established."
        }`)
    );

    if (Array.isArray(data.regression_tests)) {
        card.append(makeElement("h3", "", "Suggested regression tests"));
        const tests = makeElement("pre");
        tests.textContent = data.regression_tests.join("\n");
        card.append(tests);
    }

    const saveButton = makeElement("button", "primary-button", "Save investigation");
    saveButton.type = "button";
    saveButton.addEventListener("click", saveInvestigation);
    card.append(saveButton);

    area.append(card);
}

async function saveInvestigation() {
    if (!lastAnalysis) return;

    const button = $("analysisMessage").querySelector("button");
    if (button) {
        button.disabled = true;
        button.textContent = "Saving...";
    }

    try {
        const data = await apiRequest("/issues", {
            method: "POST",
            body: JSON.stringify(lastAnalysis)
        });

        const issue = data.issue || {};
        const message = makeElement(
            "p",
            "",
            `Saved successfully. Issue ID: ${issue.id || "Unavailable"}`
        );
        $("analysisMessage").append(message);

        if (button) button.textContent = "Investigation saved";
        await loadIssues();
    } catch (error) {
        if (button) {
            button.disabled = false;
            button.textContent = "Retry saving";
        }

        $("analysisMessage").append(
            makeElement("p", "", `Save failed: ${error.message}`)
        );
    }
}

async function submitAnalysis(event) {
    event.preventDefault();

    const bug = $("bugDescription") ? $("bugDescription").value.trim() : "";
    const code = $("sourceCode").value.trim();
    const button = $("analyzeButton");
    const area = $("analysisMessage");

    area.replaceChildren();

    if (!code) {
        area.append(makeElement("p", "", "Please paste your source code first."));
        return;
    }

    button.disabled = true;
    button.textContent = "Investigating your code...";

    try {
        const payload = {
            bug_description: bug,
            code: code
        };

        const result = await apiRequest("/analyze", {
            method: "POST",
            body: JSON.stringify(payload)
        });

        lastAnalysis = payload;
        showAnalysisResult(result);
    } catch (error) {
        lastAnalysis = null;
        area.append(makeElement("p", "", `Analysis failed: ${error.message}`));
    } finally {
        button.disabled = false;
        button.textContent = "Investigate my code →";
    }
}

async function submitPatch(event) {
    event.preventDefault();

    const original = $("originalPatchCode").value;
    const proposed = $("proposedCode").value;
    const explanation = $("patchExplanation").value.trim();
    const button = $("patchButton");
    const message = $("patchMessage");
    const resultArea = $("patchResult");

    message.replaceChildren();
    resultArea.replaceChildren();

    if (!original.trim() || !proposed.trim() || !explanation) {
        message.append(makeElement("p", "", "Please complete all three fields."));
        return;
    }

    button.disabled = true;
    button.textContent = "Generating diff...";

    try {
        const data = await apiRequest("/patch", {
            method: "POST",
            body: JSON.stringify({
                original_code: original,
                proposed_code: proposed,
                explanation: explanation
            })
        });

        const patch = data.patch;
        if (!patch || typeof patch.diff !== "string") {
            throw new Error("The server returned an invalid patch response.");
        }

        const card = makeElement("section", "patch-result-card");
        const heading = makeElement("div", "patch-result-heading");
        const title = makeElement("h3", "", "Generated patch difference");
        const badge = makeElement(
            "span",
            "status status-unverified",
            "PROPOSED — UNVERIFIED"
        );

        heading.append(title, badge);
        card.append(heading);

        const diff = makeElement("pre", "patch-diff");
        diff.textContent = patch.diff || "No differences detected.";
        card.append(diff);

        const warning = makeElement(
            "p",
            "patch-warning",
            "This is a proposed change only. No code has been executed and the fix is not verified."
        );
        card.append(warning);

        const explanationCard = makeElement(
            "p",
            "",
            `Explanation: ${patch.explanation || explanation}`
        );
        card.append(explanationCard);

        resultArea.append(card);

        message.append(
            makeElement("p", "", "Patch proposal generated successfully.")
        );
    } catch (error) {
        message.append(
            makeElement("p", "", `Patch generation failed: ${error.message}`)
        );
    } finally {
        button.disabled = false;
        button.textContent = "Generate patch diff →";
    }
}

function setupNavigation() {
    document.querySelectorAll(".nav-link").forEach((link) => {
        link.addEventListener("click", () => {
            document.querySelectorAll(".nav-link").forEach((item) => {
                item.classList.remove("active");
            });

            link.classList.add("active");
            $("sidebar").classList.remove("open");
        });
    });

    $("menuButton").addEventListener("click", () => {
        $("sidebar").classList.toggle("open");
    });
}

document.addEventListener("DOMContentLoaded", () => {
    $("analysisForm").addEventListener("submit", submitAnalysis);
    $("patchForm").addEventListener("submit", submitPatch);
    $("refreshButton").addEventListener("click", loadIssues);
    $("backToIssues").addEventListener("click", returnToIssues);

    setupNavigation();
    loadIssues();
});
