/**
 * TollGuard AI — Officer Control Center Dashboard Scripts
 */

let hourlyChartInstance = null;
let categoryChartInstance = null;
let currentChallanInModal = null;
let seenChallans = new Set();
let latestViolation = null;

// Initialize when DOM ready
document.addEventListener("DOMContentLoaded", () => {
    initClock();
    initCharts();
    refreshAllData();
    // Poll stats & new violations every 3 seconds
    setInterval(pollLiveUpdates, 3000);
});

function initClock() {
    const update = () => {
        const now = new Date();
        const str = now.toLocaleTimeString("en-GB", { hour12: false });
        const el = document.getElementById("liveClock");
        if (el) el.innerText = str;
    };
    update();
    setInterval(update, 1000);
}

function initCharts() {
    // 1. Hourly Chart
    const hCtx = document.getElementById("hourlyChart");
    if (hCtx) {
        hourlyChartInstance = new Chart(hCtx, {
            type: "bar",
            data: {
                labels: ["00:00", "04:00", "08:00", "12:00", "16:00", "20:00"],
                datasets: [{
                    label: "Violations Recorded",
                    data: [0, 0, 0, 0, 0, 0],
                    backgroundColor: "rgba(239, 68, 68, 0.7)",
                    borderColor: "#ef4444",
                    borderWidth: 1,
                    borderRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { grid: { color: "#334155" }, ticks: { color: "#94a3b8" } },
                    y: { grid: { color: "#334155" }, ticks: { color: "#94a3b8", stepSize: 1 } }
                }
            }
        });
    }

    // 2. Category Chart
    const cCtx = document.getElementById("categoryChart");
    if (cCtx) {
        categoryChartInstance = new Chart(cCtx, {
            type: "doughnut",
            data: {
                labels: ["No Helmet", "Triple Riding"],
                datasets: [{
                    data: [0, 0],
                    backgroundColor: ["#ef4444", "#f59e0b"],
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { position: "bottom", labels: { color: "#cbd5e1" } }
                }
            }
        });
    }
}

async function refreshAllData() {
    await updateStats();
    await loadViolationsTable();
    await loadRtoRecords();
    await loadOutboxLogs();
}

async function updateStats() {
    try {
        const res = await fetch("/api/stats");
        const data = await res.json();

        // Update KPI counters
        document.getElementById("kpiTotalViolations").innerText = data.total_violations.toLocaleString();
        document.getElementById("kpiTotalFines").innerText = "₹" + data.total_fines.toLocaleString();
        document.getElementById("kpiPaidCount").innerText = data.paid_count.toLocaleString();
        document.getElementById("kpiPendingReview").innerText = data.pending_review.toLocaleString();
        document.getElementById("badgePendingCount").innerText = data.pending_review;

        document.getElementById("kpiCollectionProgress").style.width = data.collection_rate + "%";
        document.getElementById("kpiCollectionRate").innerText = data.collection_rate + "%";

        // Update Charts
        if (categoryChartInstance) {
            categoryChartInstance.data.datasets[0].data = [
                data.no_helmet_count || 0,
                data.triple_riding_count || 0
            ];
            categoryChartInstance.update();
        }

        if (hourlyChartInstance && data.hourly_stats) {
            const labels = Object.keys(data.hourly_stats);
            const values = Object.values(data.hourly_stats);
            if (labels.length > 0) {
                hourlyChartInstance.data.labels = labels;
                hourlyChartInstance.data.datasets[0].data = values;
                hourlyChartInstance.update();
            }
        }
    } catch (err) {
        console.error("Stats refresh error:", err);
    }
}

async function pollLiveUpdates() {
    try {
        const res = await fetch("/api/violations?limit=1");
        const list = await res.json();
        if (list && list.length > 0) {
            const top = list[0];
            if (!seenChallans.has(top.challan_no)) {
                seenChallans.add(top.challan_no);
                renderLatestAlert(top);
                updateStats();
                loadViolationsTable();
            }
        }
    } catch (e) {}
}

function renderLatestAlert(v) {
    latestViolation = v;
    const badge = document.getElementById("latestChallanBadge");
    if (badge) badge.innerText = v.challan_no;

    const card = document.getElementById("latestViolationCard");
    if (!card) return;

    const vTypes = v.violation_types.split(",").map(item => `
        <span class="badge bg-danger bg-opacity-75 me-1">${item.trim()}</span>
    `).join("");

    card.innerHTML = `
        <div class="d-flex justify-content-between align-items-center mb-2">
            <span class="plate-badge">${v.plate_number}</span>
            <span class="fw-bold text-danger fs-6">₹${v.fine_amount.toLocaleString()}</span>
        </div>
        <div class="mb-2">${vTypes}</div>
        <div class="small text-secondary mb-1">
            <strong>Owner:</strong> ${v.rider_name || 'Verification Pending'}
        </div>
        <div class="small text-secondary mb-3">
            <strong>Location:</strong> ${v.lane_name} &bull; ${v.time}
        </div>
        <div class="d-flex gap-2">
            <button class="btn btn-sm btn-outline-info flex-grow-1" onclick="openViolationModal('${v.challan_no}')">
                <i class="bi bi-eye"></i> View Details
            </button>
            <a href="/challan/${v.challan_no}/print" target="_blank" class="btn btn-sm btn-outline-light">
                <i class="bi bi-printer"></i> Receipt
            </a>
        </div>
    `;

    // Append to live ticker list
    const ticker = document.getElementById("liveTickerList");
    if (ticker) {
        const item = document.createElement("div");
        item.className = "ticker-item new-alert";
        item.innerHTML = `
            <div class="d-flex justify-content-between align-items-center mb-1">
                <span class="plate-badge">${v.plate_number}</span>
                <span class="badge bg-danger">₹${v.fine_amount}</span>
            </div>
            <div class="small text-light fw-semibold">${v.violation_types}</div>
            <div class="d-flex justify-content-between align-items-center mt-1 text-secondary" style="font-size: 11px;">
                <span>${v.time} &bull; ${v.lane_id}</span>
                <a href="javascript:void(0)" onclick="openViolationModal('${v.challan_no}')" class="text-info text-decoration-none">Inspect &rarr;</a>
            </div>
        `;
        ticker.prepend(item);
    }
}

async function switchLane(source, laneId, laneName) {
    document.getElementById("activeLaneLabel").innerText = laneName;
    const formData = new FormData();
    formData.append("source", source);
    formData.append("lane_id", laneId);
    formData.append("lane_name", laneName);

    try {
        await fetch("/api/stream/control", { method: "POST", body: formData });
        // Refresh video element src
        const img = document.getElementById("liveFeedImg");
        if (img) img.src = "/api/stream/live?t=" + Date.now();
    } catch (e) {
        alert("Camera switch error: " + e);
    }
}

function promptCustomSource() {
    const url = prompt("Enter RTSP Stream URL or Video File Path (e.g. rtsp://... or C:\\test.mp4):");
    if (url && url.trim()) {
        switchLane(url.trim(), "LANE_CUSTOM", "Custom Camera Feed");
    }
}

// --- Upload Test Media Handler ---
async function uploadTestMedia() {
    const input = document.getElementById("uploadInput");
    if (!input.files || input.files.length === 0) {
        alert("Please choose an image or video file first.");
        return;
    }

    const file = input.files[0];
    const formData = new FormData();
    formData.append("file", file);
    formData.append("lane_id", "LANE_01");

    const btn = event.target;
    btn.disabled = true;
    btn.innerText = "Analyzing with YOLO & OCR...";

    try {
        const res = await fetch("/api/process/image", {
            method: "POST",
            body: formData
        });
        const data = await res.json();
        if (data.success) {
            if (data.violation_record) {
                renderLatestAlert(data.violation_record);
                openViolationModal(data.violation_record.challan_no);
            } else {
                alert("Scan Complete: No violations detected in uploaded frame.");
            }
            refreshAllData();
        } else {
            alert("Error analyzing file: " + (data.error || "Unknown"));
        }
    } catch (e) {
        alert("Upload error: " + e);
    } finally {
        btn.disabled = false;
        btn.innerText = "Run AI Scan";
    }
}

// --- Load Violations Table ---
async function loadViolationsTable() {
    const search = document.getElementById("searchViolations")?.value || "";
    const status = document.getElementById("filterStatus")?.value || "ALL";
    const lane = document.getElementById("filterLane")?.value || "ALL";

    let url = `/api/violations?limit=100&search=${encodeURIComponent(search)}&status=${encodeURIComponent(status)}&lane=${encodeURIComponent(lane)}`;
    
    try {
        const res = await fetch(url);
        const rows = await res.json();
        const tbody = document.getElementById("violationsTableBody");
        if (!tbody) return;

        if (rows.length === 0) {
            tbody.innerHTML = `<tr><td colspan="9" class="text-center py-4 text-secondary">No traffic violations match criteria.</td></tr>`;
            return;
        }

        tbody.innerHTML = rows.map(r => {
            let statusBadge = "bg-secondary";
            if (r.status === "PENDING_REVIEW") statusBadge = "bg-warning text-dark";
            else if (r.status === "CHALLAN_ISSUED") statusBadge = "bg-danger";
            else if (r.status === "PAID") statusBadge = "bg-success";
            else if (r.status === "DISMISSED") statusBadge = "bg-secondary";

            const emailIcon = r.email_sent ? 
                '<span class="badge bg-success bg-opacity-25 text-success"><i class="bi bi-check-all"></i> Sent</span>' :
                '<span class="badge bg-secondary">Pending</span>';

            return `
                <tr>
                    <td class="font-monospace text-info fw-bold">${r.challan_no}</td>
                    <td class="small text-secondary">${r.date}<br><span class="text-light">${r.time}</span></td>
                    <td><span class="plate-badge">${r.plate_number}</span></td>
                    <td><span class="badge bg-danger bg-opacity-75">${r.violation_types}</span></td>
                    <td class="fw-bold text-danger">₹${r.fine_amount.toLocaleString()}</td>
                    <td>
                        <div class="fw-semibold text-light">${r.rider_name || 'Unregistered'}</div>
                        <div class="small text-secondary">${r.vehicle_model || ''}</div>
                    </td>
                    <td><span class="badge ${statusBadge}">${r.status.replace('_', ' ')}</span></td>
                    <td>${emailIcon}</td>
                    <td class="text-end">
                        <button class="btn btn-sm btn-outline-info me-1" onclick="openViolationModal('${r.challan_no}')" title="Inspect Violation">
                            <i class="bi bi-eye"></i>
                        </button>
                        <a href="/challan/${r.challan_no}/print" target="_blank" class="btn btn-sm btn-outline-light" title="Print E-Challan">
                            <i class="bi bi-printer"></i>
                        </a>
                    </td>
                </tr>
            `;
        }).join("");

    } catch (e) {
        console.error("Error loading violations:", e);
    }
}

// --- Deep-Dive Violation Modal ---
async function openViolationModal(challanNo) {
    currentChallanInModal = challanNo;
    try {
        const res = await fetch(`/api/violations/${challanNo}`);
        const v = await res.json();
        if (v.error) return alert(v.error);

        document.getElementById("modalChallanTitle").innerText = `E-Challan Case Review: ${v.challan_no}`;
        document.getElementById("modalPrintBtn").href = `/challan/${v.challan_no}/print`;

        const body = document.getElementById("violationModalBody");
        body.innerHTML = `
            <div class="row g-4">
                <div class="col-lg-7">
                    <div class="bg-black rounded border border-secondary p-2 text-center mb-3">
                        <img src="${v.image_url}" class="img-fluid rounded" alt="Evidence" style="max-height: 380px;">
                        <div class="small text-secondary mt-1">High-Definition Camera AI Evidence</div>
                    </div>
                    <div class="d-flex align-items-center gap-3 p-3 bg-dark-subtle rounded border border-secondary">
                        <div>
                            <div class="small text-secondary mb-1">Cropped Plate (ANPR):</div>
                            ${v.plate_crop_url ? `<img src="${v.plate_crop_url}" style="height: 50px;" class="border rounded bg-black p-1">` : '<span class="text-muted">No crop</span>'}
                        </div>
                        <div class="flex-grow-1">
                            <label class="form-label small text-secondary mb-1">Edit / Correct License Plate:</label>
                            <div class="input-group input-group-sm">
                                <input type="text" class="form-control font-monospace fw-bold text-warning bg-dark border-secondary" id="modalEditPlate" value="${v.plate_number}">
                                <button class="btn btn-warning" onclick="savePlateCorrection()">
                                    Re-match RTO & Update
                                </button>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="col-lg-5">
                    <h6 class="text-uppercase text-secondary small fw-bold mb-3">Rider & Citation Profile</h6>
                    <table class="table table-sm table-dark mb-3 small">
                        <tr><td class="text-secondary">Owner Name:</td><td class="fw-bold">${v.rider_name || 'Not Found'}</td></tr>
                        <tr><td class="text-secondary">Rider Email:</td><td>${v.rider_email || 'None'}</td></tr>
                        <tr><td class="text-secondary">Phone:</td><td>${v.rider_phone || 'None'}</td></tr>
                        <tr><td class="text-secondary">Vehicle:</td><td>${v.vehicle_model || 'Two-Wheeler'}</td></tr>
                        <tr><td class="text-secondary">Location:</td><td>${v.location}</td></tr>
                        <tr><td class="text-secondary">Lane:</td><td>${v.lane_name}</td></tr>
                        <tr><td class="text-secondary">Time:</td><td>${v.date} &bull; ${v.time}</td></tr>
                        <tr><td class="text-secondary">Offenses:</td><td class="text-danger fw-bold">${v.violation_types}</td></tr>
                        <tr><td class="text-secondary">Assessed Fine:</td><td class="text-warning fw-bold fs-6">₹${v.fine_amount}</td></tr>
                    </table>

                    <div class="mb-3">
                        <label class="form-label small text-secondary">Officer Citation Status:</label>
                        <select class="form-select form-select-sm bg-dark text-light border-secondary mb-2" id="modalStatusSelect" onchange="updateChallanStatus(this.value)">
                            <option value="PENDING_REVIEW" ${v.status === 'PENDING_REVIEW' ? 'selected' : ''}>Pending Review</option>
                            <option value="CHALLAN_ISSUED" ${v.status === 'CHALLAN_ISSUED' ? 'selected' : ''}>Challan Issued</option>
                            <option value="PAID" ${v.status === 'PAID' ? 'selected' : ''}>Paid / Settled</option>
                            <option value="DISMISSED" ${v.status === 'DISMISSED' ? 'selected' : ''}>Dismissed (False Positive)</option>
                        </select>
                    </div>

                    <div class="p-3 bg-black bg-opacity-50 rounded border border-secondary">
                        <label class="form-label small text-secondary mb-1">Custom Recipient Email Override:</label>
                        <div class="input-group input-group-sm">
                            <input type="email" class="form-control bg-dark text-light border-secondary" id="modalCustomEmail" placeholder="${v.rider_email || 'rider@gmail.com'}">
                            <button class="btn btn-outline-warning" onclick="resendCurrentEmail()">
                                Send Summons
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;

        const modalEl = document.getElementById("violationModal");
        const modal = new bootstrap.Modal(modalEl);
        modal.show();

    } catch (e) {
        alert("Error viewing details: " + e);
    }
}

async function savePlateCorrection() {
    if (!currentChallanInModal) return;
    const newPlate = document.getElementById("modalEditPlate").value.trim();
    if (!newPlate) return alert("Please enter a valid plate.");

    const fd = new FormData();
    fd.append("plate", newPlate);

    try {
        const res = await fetch(`/api/violations/${currentChallanInModal}/plate`, { method: "POST", body: fd });
        const data = await res.json();
        if (data.success) {
            alert("Plate updated and RTO re-matched!");
            openViolationModal(currentChallanInModal);
            refreshAllData();
        }
    } catch (e) {
        alert("Error updating plate: " + e);
    }
}

async function updateChallanStatus(status) {
    if (!currentChallanInModal) return;
    const fd = new FormData();
    fd.append("status", status);

    try {
        await fetch(`/api/violations/${currentChallanInModal}/status`, { method: "POST", body: fd });
        refreshAllData();
    } catch (e) {
        alert("Error updating status: " + e);
    }
}

async function resendCurrentEmail() {
    if (!currentChallanInModal) return;
    const custom = document.getElementById("modalCustomEmail")?.value.trim();
    const fd = new FormData();
    if (custom) fd.append("custom_email", custom);

    try {
        const res = await fetch(`/api/violations/${currentChallanInModal}/resend-email`, { method: "POST", body: fd });
        const data = await res.json();
        alert(data.message || "Email summons dispatched!");
        refreshAllData();
    } catch (e) {
        alert("Email dispatch error: " + e);
    }
}

// --- RTO Registry Management ---
async function loadRtoRecords() {
    const search = document.getElementById("searchRtoInput")?.value || "";
    try {
        const res = await fetch(`/api/rto/list?search=${encodeURIComponent(search)}`);
        const list = await res.json();
        const tbody = document.getElementById("rtoTableBody");
        if (!tbody) return;

        tbody.innerHTML = list.map(r => `
            <tr>
                <td><span class="plate-badge">${r.plate_number}</span></td>
                <td class="fw-semibold text-light">${r.owner_name}</td>
                <td class="text-info">${r.email}</td>
                <td>${r.phone}</td>
                <td>${r.vehicle_model}</td>
                <td>${r.rto_office}</td>
                <td><span class="badge bg-success">${r.status}</span></td>
            </tr>
        `).join("");
    } catch (e) {
        console.error("Error loading RTO records:", e);
    }
}

async function submitNewRto(e) {
    e.preventDefault();
    const fd = new FormData();
    fd.append("plate_number", document.getElementById("rtoNewPlate").value);
    fd.append("owner_name", document.getElementById("rtoNewOwner").value);
    fd.append("email", document.getElementById("rtoNewEmail").value);
    fd.append("phone", document.getElementById("rtoNewPhone").value);
    fd.append("vehicle_model", document.getElementById("rtoNewModel").value);

    try {
        const res = await fetch("/api/rto/upsert", { method: "POST", body: fd });
        const data = await res.json();
        if (data.success) {
            alert("Vehicle registered successfully in RTO database!");
            bootstrap.Modal.getInstance(document.getElementById("newRtoModal")).hide();
            loadRtoRecords();
        }
    } catch (err) {
        alert("Error adding vehicle: " + err);
    }
}

// --- Outbox / Email Logs ---
async function loadOutboxLogs() {
    try {
        const res = await fetch("/api/email/logs");
        const list = await res.json();
        const tbody = document.getElementById("outboxTableBody");
        if (!tbody) return;

        if (list.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-secondary">No emails recorded in outbox yet.</td></tr>`;
            return;
        }

        window._cachedEmails = list;

        tbody.innerHTML = list.map((m, idx) => `
            <tr>
                <td class="small text-secondary">#${m.id}</td>
                <td class="font-monospace text-info">${m.challan_no}</td>
                <td class="fw-semibold text-light">${m.recipient}</td>
                <td class="small text-secondary">${m.sent_at}</td>
                <td>
                    <span class="badge ${m.status === 'DELIVERED' ? 'bg-success' : 'bg-primary'}">
                        ${m.status}
                    </span>
                </td>
                <td class="small text-truncate" style="max-width: 250px;">${m.subject}</td>
                <td class="text-end">
                    <button class="btn btn-sm btn-outline-info" onclick="openEmailPreview(${idx})">
                        <i class="bi bi-eye"></i> Preview
                    </button>
                </td>
            </tr>
        `).join("");
    } catch (e) {
        console.error("Error loading email logs:", e);
    }
}

function openEmailPreview(idx) {
    const item = window._cachedEmails && window._cachedEmails[idx];
    if (!item) return;
    const iframe = document.getElementById("emailPreviewIframe");
    if (iframe) {
        iframe.srcdoc = item.html_preview;
        const modal = new bootstrap.Modal(document.getElementById("emailPreviewModal"));
        modal.show();
    }
}

// --- Toll Settings ---
async function saveSettings(e) {
    e.preventDefault();
    const fd = new FormData();
    fd.append("toll_location", document.getElementById("cfgLocation").value);
    fd.append("fine_no_helmet", document.getElementById("cfgFineHelmet").value);
    fd.append("fine_triple_riding", document.getElementById("cfgFineTriple").value);
    fd.append("email_sender", document.getElementById("cfgEmailSender").value);
    fd.append("email_password", document.getElementById("cfgEmailPassword").value);
    fd.append("default_test_email", document.getElementById("cfgDefaultTestEmail").value);

    try {
        const res = await fetch("/api/config", { method: "POST", body: fd });
        const data = await res.json();
        alert(data.message || "Settings saved successfully!");
        document.getElementById("headerLocation").innerText = document.getElementById("cfgLocation").value;
    } catch (err) {
        alert("Error saving settings: " + err);
    }
}

async function sendTestEmailPrompt() {
    const email = prompt("Enter email address to receive test summons ping:", document.getElementById("cfgDefaultTestEmail").value);
    if (!email) return;

    const fd = new FormData();
    fd.append("email", email);

    try {
        const res = await fetch("/api/email/test", { method: "POST", body: fd });
        const data = await res.json();
        alert(data.message || "Test email processed!");
        loadOutboxLogs();
    } catch (e) {
        alert("Error sending test email: " + e);
    }
}
