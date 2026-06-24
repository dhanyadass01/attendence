// State Variables
let currentPanel = 'dashboard';
let studentsList = [];
let selectedStudentForCertificates = null;

// WorkSync Calendar State
let trackerStudentId = null;
let studentHistory = []; // Holds full attendance history for selected student
let calendarYear = new Date().getFullYear();
let calendarMonth = new Date().getMonth(); // 0-11
let selectedDay = new Date().getDate(); // currently active selected date

const MONTH_NAMES = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December"
];

// Helper Functions
const getTodayString = () => {
  const d = new Date();
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
};

const getDaysAgoString = (days) => {
  const d = new Date();
  d.setDate(d.getDate() - days);
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
};

let dashboardDate = getTodayString();
let attendanceDate = getTodayString();
let attendanceSession = 'FN';
let reportStartDate = getDaysAgoString(7);
let reportEndDate = getTodayString();

// Toast Notifications
function showToast(message, type = 'success') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  
  let icon = '';
  if (type === 'success') {
    icon = `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>`;
  } else {
    icon = `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>`;
  }
  
  toast.innerHTML = `${icon}<span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.classList.add('fade-out');
    setTimeout(() => {
      toast.remove();
    }, 300);
  }, 4000);
}

// Modal controls
function openModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.add('active');
  }
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) {
    modal.classList.remove('active');
    const form = modal.querySelector('form');
    if (form) form.reset();
    const preview = modal.querySelector('.file-preview-container');
    if (preview) {
      preview.style.display = 'none';
      preview.innerHTML = '';
    }
  }
}

// Global modal exit on background click
window.addEventListener('click', (e) => {
  if (e.target.classList.contains('modal-overlay')) {
    e.target.classList.remove('active');
    const form = e.target.querySelector('form');
    if (form) form.reset();
    const preview = e.target.querySelector('.file-preview-container');
    if (preview) {
      preview.style.display = 'none';
      preview.innerHTML = '';
    }
  }
});

// Setup File Upload Drag & Drop and Preview logic
function setupFileUpload(zoneId, inputId, previewId) {
  const zone = document.getElementById(zoneId);
  const input = document.getElementById(inputId);
  const preview = document.getElementById(previewId);

  if (!zone || !input || !preview) return;

  zone.addEventListener('click', () => input.click());

  zone.addEventListener('dragover', (e) => {
    e.preventDefault();
    zone.classList.add('dragover');
  });

  zone.addEventListener('dragleave', () => {
    zone.classList.remove('dragover');
  });

  zone.addEventListener('drop', (e) => {
    e.preventDefault();
    zone.classList.remove('dragover');
    if (e.dataTransfer.files.length) {
      input.files = e.dataTransfer.files;
      handleFileSelected(input.files[0], preview);
    }
  });

  input.addEventListener('change', () => {
    if (input.files.length) {
      handleFileSelected(input.files[0], preview);
    }
  });
}

function handleFileSelected(file, previewContainer) {
  previewContainer.style.display = 'flex';
  previewContainer.innerHTML = '';
  
  const ext = file.name.split('.').pop().toLowerCase();
  const isImage = ['jpg', 'jpeg', 'png'].includes(ext);
  
  let icon = '';
  if (ext === 'pdf') {
    icon = `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="#dc2626" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>`;
  } else {
    icon = `<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="#86198f" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><polyline points="21 15 16 10 5 21"/></svg>`;
  }

  const infoDiv = document.createElement('div');
  infoDiv.className = 'file-preview-info';
  infoDiv.innerHTML = `
    <div class="file-preview-icon">${icon}</div>
    <span class="file-preview-name">${file.name}</span>
  `;

  const removeBtn = document.createElement('button');
  removeBtn.type = 'button';
  removeBtn.className = 'file-preview-remove';
  removeBtn.innerHTML = `<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>`;
  removeBtn.onclick = (e) => {
    e.stopPropagation();
    previewContainer.style.display = 'none';
    previewContainer.innerHTML = '';
    const inputId = previewContainer.id.replace('-preview', '-file');
    const input = document.getElementById(inputId);
    if (input) input.value = '';
    const thumb = previewContainer.parentNode.querySelector('.file-preview-thumbnail');
    if (thumb) thumb.remove();
  };

  previewContainer.appendChild(infoDiv);
  previewContainer.appendChild(removeBtn);

  if (isImage) {
    const reader = new FileReader();
    reader.onload = (e) => {
      const img = document.createElement('img');
      img.className = 'file-preview-thumbnail';
      img.src = e.target.result;
      previewContainer.parentNode.appendChild(img);
    };
    const oldThumb = previewContainer.parentNode.querySelector('.file-preview-thumbnail');
    if (oldThumb) oldThumb.remove();
    reader.readAsDataURL(file);
  } else {
    const oldThumb = previewContainer.parentNode.querySelector('.file-preview-thumbnail');
    if (oldThumb) oldThumb.remove();
  }
}

// App Initialization
document.addEventListener('DOMContentLoaded', () => {
  // Bind dates
  document.getElementById('attendance-date').value = attendanceDate;
  document.getElementById('report-start-date').value = reportStartDate;
  document.getElementById('report-end-date').value = reportEndDate;

  // Init file zones
  setupFileUpload('absent-upload-zone', 'absent-file', 'absent-file-preview');
  setupFileUpload('od-upload-zone', 'od-file', 'od-file-preview');
  setupFileUpload('cert-upload-zone', 'cert-file', 'cert-file-preview');

  // Sidebar navigation panel switching
  document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
      e.preventDefault();
      const target = item.getAttribute('data-target');
      switchPanel(target);
    });
  });

  // Mobile Bottom Navigation switching
  document.querySelectorAll('.bottom-nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
      e.preventDefault();
      const target = item.getAttribute('data-target');
      switchPanel(target);
    });
  });

  // Month navigation buttons
  document.getElementById('btn-month-prev').addEventListener('click', () => {
    calendarMonth--;
    if (calendarMonth < 0) {
      calendarMonth = 11;
      calendarYear--;
    }
    updateCalendarDisplay();
  });

  document.getElementById('btn-month-next').addEventListener('click', () => {
    calendarMonth++;
    if (calendarMonth > 11) {
      calendarMonth = 0;
      calendarYear++;
    }
    updateCalendarDisplay();
  });

  // Dropdown select student listener on dashboard
  document.getElementById('tracker-student-select').addEventListener('change', (e) => {
    trackerStudentId = parseInt(e.target.value);
    loadStudentTrackerData();
  });

  // Attendance date picker listener
  document.getElementById('attendance-date').addEventListener('change', (e) => {
    attendanceDate = e.target.value;
    loadAttendance();
  });

  // Attendance session listener
  document.getElementById('attendance-session').addEventListener('change', (e) => {
    attendanceSession = e.target.value;
    loadAttendance();
  });

  // Clear Attendance listener
  document.getElementById('btn-clear-attendance').addEventListener('click', async () => {
    if (!confirm(`Are you sure you want to clear attendance for ${attendanceDate} (${attendanceSession})?`)) return;
    try {
      const res = await fetch(`/api/attendance/clear?date=${attendanceDate}&session=${attendanceSession}`, { method: 'DELETE' });
      if (!res.ok) throw new Error('Failed to clear attendance.');
      showToast('Attendance session cleared.');
      loadAttendance();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  // Search input listeners
  document.getElementById('attendance-search').addEventListener('input', (e) => {
    filterAttendanceTable(e.target.value);
  });

  document.getElementById('activities-student-search').addEventListener('input', (e) => {
    filterActivitiesStudentList(e.target.value);
  });


  // Forms Submissions
  document.getElementById('form-mark-absent').addEventListener('submit', handleSaveAbsent);
  document.getElementById('form-mark-od').addEventListener('submit', handleSaveOD);
  document.getElementById('form-upload-cert').addEventListener('submit', handleUploadCertificate);

  // Report triggers
  document.getElementById('btn-generate-report').addEventListener('click', generateWeeklyReport);
  document.getElementById('btn-download-excel').addEventListener('click', () => downloadReport('xlsx'));
  document.getElementById('btn-download-pdf').addEventListener('click', () => downloadReport('pdf'));

  // Batch Present trigger
  document.getElementById('btn-batch-present').addEventListener('click', handleBatchPresent);

  // Open certificate upload modal trigger
  document.getElementById('btn-open-upload-cert').addEventListener('click', () => {
    openModal('modal-upload-cert');
    document.getElementById('cert-event-date').value = getTodayString();
  });

  // Initial Load
  switchPanel('dashboard');

  // Individual Report: search filter for student dropdown
  document.getElementById('indiv-report-search').addEventListener('input', (e) => {
    filterIndivReportDropdown(e.target.value);
  });

  // Individual Report: Preview Stats button
  document.getElementById('btn-preview-indiv-report').addEventListener('click', previewIndivReport);

  // Individual Report: Download PDF button
  document.getElementById('btn-download-indiv-pdf').addEventListener('click', downloadIndivReport);

  // OD Document Upload form
  document.getElementById('form-od-upload-doc').addEventListener('submit', handleOdDocUpload);
  setupFileUpload('od-doc-upload-zone', 'od-doc-file', 'od-doc-file-preview');
});

// Panel navigation router
function switchPanel(panelId) {
  currentPanel = panelId;

  // Update Desktop Sidebar active states
  document.querySelectorAll('.nav-item').forEach(i => {
    if (i.getAttribute('data-target') === panelId) {
      i.classList.add('active');
    } else {
      i.classList.remove('active');
    }
  });

  // Update Mobile Bottom Nav active states
  document.querySelectorAll('.bottom-nav-item').forEach(i => {
    if (i.getAttribute('data-target') === panelId) {
      i.classList.add('active');
    } else {
      i.classList.remove('active');
    }
  });

  // Switch content panel visibility
  document.querySelectorAll('.content-panel').forEach(p => {
    if (p.id === panelId) {
      p.classList.add('active');
    } else {
      p.classList.remove('active');
    }
  });

  triggerPanelLoad();
}

function triggerPanelLoad() {
  if (currentPanel === 'dashboard') {
    initDashboard();
  } else if (currentPanel === 'attendance') {
    loadAttendance();
  } else if (currentPanel === 'activities') {
    loadActivities();
  } else if (currentPanel === 'reports') {
    loadReportsPanel();
  }
}

// Fetch all registered students
async function fetchStudents(searchQuery = '') {
  try {
    const url = searchQuery ? `/api/students?q=${encodeURIComponent(searchQuery)}` : '/api/students';
    const response = await fetch(url);
    if (!response.ok) throw new Error('Failed to fetch students.');
    studentsList = await response.json();
    return studentsList;
  } catch (error) {
    showToast(error.message, 'error');
    return [];
  }
}

// --- PANEL 1: DASHBOARD ---
async function initDashboard() {
  const students = await fetchStudents();
  
  // 1. Render student selector dropdown
  const select = document.getElementById('tracker-student-select');
  select.innerHTML = '';
  
  if (students.length === 0) {
    select.innerHTML = '<option value="">No Students Registered</option>';
    document.getElementById('timeline-container').innerHTML = `
      <div style="text-align:center; padding: 2rem; color: var(--text-muted);">
        No students found. The student roster is pre-loaded automatically.
      </div>`;
    return;
  }

  students.forEach(s => {
    const option = document.createElement('option');
    option.value = s.id;
    option.textContent = `${s.roll_no} - ${s.name}`;
    select.appendChild(option);
  });

  // Select first student by default if not set
  if (!trackerStudentId || !students.find(s => s.id === trackerStudentId)) {
    trackerStudentId = students[0].id;
  }
  select.value = trackerStudentId;

  // 2. Fetch today's class summary stats
  loadTodayClassSummary();

  // 3. Load tracker data
  loadStudentTrackerData();
}

async function loadTodayClassSummary() {
  try {
    const response = await fetch(`/api/attendance?date=${dashboardDate}`);
    if (!response.ok) throw new Error('Failed to fetch today\'s attendance stats.');
    const attendanceRecords = await response.json();
    
    let presents = 0;
    let absents = 0;
    let ods = 0;
    
    attendanceRecords.forEach(r => {
      if (r.status === 'Present') presents++;
      else if (r.status === 'Absent') absents++;
      else if (r.status === 'OD') ods++;
    });

    document.getElementById('today-total-students').textContent = attendanceRecords.length;
    document.getElementById('today-present-count').textContent = presents;
    document.getElementById('today-absent-count').textContent = absents;
    document.getElementById('today-od-count').textContent = ods;

  } catch (error) {
    console.error(error);
  }
}

async function loadStudentTrackerData() {
  if (!trackerStudentId) return;

  try {
    // Fetch full history for the student
    const response = await fetch(`/api/students/${trackerStudentId}/history`);
    if (!response.ok) throw new Error('Failed to fetch student attendance history.');
    studentHistory = await response.json();
    
    // Set calendar month/year state to matching last recorded day (or keep current date)
    // For smooth visual, let's render the calendar and history logs
    updateCalendarDisplay();

  } catch (error) {
    showToast(error.message, 'error');
  }
}

function updateCalendarDisplay() {
  // Update header text
  document.getElementById('current-month-display').textContent = `${MONTH_NAMES[calendarMonth]} ${calendarYear}`;
  
  // Render Calendar cell elements
  renderCalendar();
  
  // Calculate summary counts for the viewed month
  calculateMonthlySummary();

  // Render recent activity list
  renderTimeline();
}

function calculateMonthlySummary() {
  let presents = 0;
  let absents = 0;
  let ods = 0;

  studentHistory.forEach(h => {
    const d = new Date(h.date);
    if (d.getFullYear() === calendarYear && d.getMonth() === calendarMonth) {
      if (h.status === 'Present') presents++;
      else if (h.status === 'Absent') absents++;
      else if (h.status === 'OD') ods++;
    }
  });

  document.getElementById('sync-present-val').textContent = String(presents).padStart(2, '0');
  document.getElementById('sync-absent-val').textContent = String(absents).padStart(2, '0');
  document.getElementById('sync-od-val').textContent = String(ods).padStart(2, '0');
}

function renderCalendar() {
  const grid = document.getElementById('calendar-grid');
  
  // Clear old cells (keep day labels S, M, T, W, T, F, S)
  const labels = grid.querySelectorAll('.calendar-day-label');
  grid.innerHTML = '';
  labels.forEach(l => grid.appendChild(l));

  const firstDayIndex = new Date(calendarYear, calendarMonth, 1).getDay();
  const numDays = new Date(calendarYear, calendarMonth + 1, 0).getDate();
  const numDaysPrevMonth = new Date(calendarYear, calendarMonth, 0).getDate();

  // 1. Previous Month padding days
  for (let i = firstDayIndex - 1; i >= 0; i--) {
    const dayNum = numDaysPrevMonth - i;
    const cell = document.createElement('div');
    cell.className = 'calendar-cell muted empty';
    cell.textContent = dayNum;
    grid.appendChild(cell);
  }

  // 2. Current Month days
  for (let day = 1; day <= numDays; day++) {
    const cell = document.createElement('div');
    cell.className = 'calendar-cell';
    cell.textContent = day;
    
    // Construct date string formatted as YYYY-MM-DD
    const dateStr = `${calendarYear}-${String(calendarMonth + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
    
    // Set selected active day circle
    if (day === selectedDay) {
      cell.classList.add('selected');
    }

    // Check if we have an attendance status for this date
    const record = studentHistory.find(h => h.date === dateStr);
    if (record) {
      const dot = document.createElement('span');
      dot.className = 'calendar-status-dot';
      if (record.status === 'Present') dot.classList.add('dot-present');
      else if (record.status === 'Absent') dot.classList.add('dot-absent');
      else if (record.status === 'OD') dot.classList.add('dot-od');
      cell.appendChild(dot);
    }

    // Click handler to select date
    cell.addEventListener('click', () => {
      selectedDay = day;
      // Re-render calendar to update selected state circle
      renderCalendar();
      // Render timeline for the selected date
      renderTimeline(dateStr);
    });

    grid.appendChild(cell);
  }

  // 3. Next Month padding days
  const totalCellsSoFar = firstDayIndex + numDays;
  const remainingCells = 42 - totalCellsSoFar; // 6 rows standard grid
  for (let day = 1; day <= remainingCells; day++) {
    const cell = document.createElement('div');
    cell.className = 'calendar-cell muted empty';
    cell.textContent = day;
    grid.appendChild(cell);
  }
}

function formatDateToDayString(dateStr) {
  const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const d = new Date(dateStr);
  if (isNaN(d.getTime())) return dateStr;
  return `${days[d.getDay()]}, ${months[d.getMonth()]} ${String(d.getDate()).padStart(2, '0')}`;
}

function renderTimeline(filterDate = null) {
  const container = document.getElementById('timeline-container');
  container.innerHTML = '';

  // Get logs for the current viewed month
  let logs = studentHistory.filter(h => {
    const d = new Date(h.date);
    return d.getFullYear() === calendarYear && d.getMonth() === calendarMonth;
  });

  // If clicked a calendar cell date, we filter by that specific date first
  if (filterDate) {
    logs = logs.filter(h => h.date === filterDate);
  }

  if (logs.length === 0) {
    container.innerHTML = `
      <div style="text-align:center; padding: 2rem; color: var(--text-muted); font-size: 0.85rem;">
        No attendance logged ${filterDate ? 'for this date' : 'in this month'}.
      </div>`;
    return;
  }

  logs.forEach(l => {
    const formattedDate = formatDateToDayString(l.date);
    const card = document.createElement('div');
    
    if (l.status === 'Present') {
      card.className = 'timeline-card present';
      card.innerHTML = `
        <div class="timeline-card-details">
          <span class="timeline-card-date">${formattedDate}</span>
          <span class="timeline-card-subtitle">Full Session</span>
          <div class="timeline-card-info-grid">
            <div class="timeline-info-col">
              <span class="timeline-info-label">Clock in</span>
              <span class="timeline-info-val">08:30 AM</span>
            </div>
            <div class="timeline-info-col">
              <span class="timeline-info-label">Clock out</span>
              <span class="timeline-info-val">05:30 PM</span>
            </div>
            <div class="timeline-info-col">
              <span class="timeline-info-label">Total</span>
              <span class="timeline-info-val">9h 00m</span>
            </div>
          </div>
        </div>
        <span class="timeline-card-badge present">Present</span>
      `;
    } 
    else if (l.status === 'Absent') {
      card.className = 'timeline-card absent';
      let fileLink = '';
      if (l.leave_letter_path) {
        fileLink = `<a href="/${l.leave_letter_path}" target="_blank" style="color:var(--color-absent); font-weight:700; text-decoration:none; margin-top:0.25rem; display:block; font-size:0.75rem;">Download Letter</a>`;
      }
      card.innerHTML = `
        <div class="timeline-card-details">
          <span class="timeline-card-date">${formattedDate}</span>
          <span class="timeline-card-subtitle">Excuse Details: ${l.absent_reason || 'Not specified'}</span>
          <div class="timeline-no-punch">
            <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
            <span>No punch data recorded for this date.</span>
          </div>
          ${fileLink}
        </div>
        <span class="timeline-card-badge absent">Absent</span>
      `;
    } 
    else if (l.status === 'OD') {
      card.className = 'timeline-card od';
      card.innerHTML = `
        <div class="timeline-card-details">
          <span class="timeline-card-date">${formattedDate}</span>
          <span class="timeline-card-subtitle">${l.od_type} • Event: ${l.od_event_name}</span>
          <div class="timeline-card-info-grid">
            <div class="timeline-info-col">
              <span class="timeline-info-label">Venue</span>
              <span class="timeline-info-val">${l.od_place}</span>
            </div>
            <div class="timeline-info-col">
              <span class="timeline-info-label">Reason</span>
              <span class="timeline-info-val">${l.od_reason}</span>
            </div>
            <div class="timeline-info-col">
              <span class="timeline-info-label">Document</span>
              <span class="timeline-info-val"><a href="/${l.od_letter_path}" target="_blank" style="color:var(--color-od); text-decoration:none;">View Letter</a></span>
            </div>
          </div>
        </div>
        <span class="timeline-card-badge od">On-Duty</span>
      `;
    }
    
    container.appendChild(card);
  });
}

// --- PANEL 2: DAILY ATTENDANCE + PERCENTAGE TRACKER ---
const TOTAL_WORKING_DAYS = 90;
const MAX_LEAVE = 22;
const MIN_ATTENDANCE_PCT = 75;

let fullAttendanceList = [];   // merged daily + stats
let statsMap = {};             // student_id -> stats object

async function loadAttendance() {
  try {
    // Fetch both daily attendance and cumulative stats in parallel
    const [attRes, statsRes] = await Promise.all([
      fetch(`/api/attendance?date=${attendanceDate}&session=${attendanceSession}`),
      fetch('/api/students/stats')
    ]);
    if (!attRes.ok)   throw new Error('Failed to load attendance.');
    if (!statsRes.ok) throw new Error('Failed to load attendance stats.');

    const attList   = await attRes.json();
    const statsList = await statsRes.json();

    // Build a lookup map: student_id -> stats
    statsMap = {};
    statsList.forEach(s => { statsMap[s.student_id] = s; });

    // Merge: add stats fields onto each attendance record
    fullAttendanceList = attList.map(r => ({
      ...r,
      ...(statsMap[r.student_id] || {})
    }));

    renderAttendanceTable(fullAttendanceList);
  } catch (error) {
    showToast(error.message, 'error');
  }
}

function getPctColorClass(pct) {
  if (pct >= 85)                   return 'pct-green';
  if (pct >= MIN_ATTENDANCE_PCT)   return 'pct-orange';
  return 'pct-red';
}

function renderAttendanceTable(records) {
  const tbody = document.querySelector('#mark-attendance-table tbody');
  tbody.innerHTML = '';

  if (records.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:2rem 0;">No student records registered yet.</td></tr>`;
    return;
  }

  records.forEach(r => {
    const tr = document.createElement('tr');
    tr.id = `attendance-row-${r.student_id}`;

    /* ── Today's action buttons active state ── */
    const pActive = r.status === 'Present' ? 'active-present' : '';
    const aActive = r.status === 'Absent'  ? 'active-absent'  : '';
    const oActive = r.status === 'OD'      ? 'active-od'      : '';

    /* ── Attendance stats (fall back to 0 if not yet fetched) ── */
    const presentDays    = r.present_days          ?? 0;
    const absentDays     = r.absent_days           ?? 0;
    const pct            = r.attendance_percentage ?? 0;
    const safeLeave      = r.remaining_safe_leave  ?? MAX_LEAVE;

    const pctClass       = getPctColorClass(pct);
    const pctBarWidth    = Math.min(pct, 100).toFixed(1);

    /* Absent days colour */
    const absentClass = absentDays > 0 ? 'absent-count' : '';

    /* Safe-leave colour */
    let safeLeaveClass = 'leave-ok';
    if (safeLeave <= 0)       safeLeaveClass = 'leave-danger';
    else if (safeLeave <= 5)  safeLeaveClass = 'leave-warn';

    /* Warning messages */
    let pctWarning       = '';
    let leaveWarning     = '';
    if (pct < MIN_ATTENDANCE_PCT) {
      pctWarning = `<div class="att-warning warn-below">❌ Attendance below minimum requirement.</div>`;
    }
    if (safeLeave <= 5 && safeLeave > 0) {
      leaveWarning = `<div class="att-warning warn-leave">⚠️ Only ${safeLeave} safe leave${safeLeave === 1 ? '' : 's'} remaining.</div>`;
    } else if (safeLeave <= 0) {
      leaveWarning = `<div class="att-warning warn-below">❌ No safe leaves remaining.</div>`;
    }

    /* Details link for Absent/OD */
    let detailsLink = '';
    if (r.status === 'Absent') {
      detailsLink = `<div class="btn-detail-link" onclick="viewAttendanceDetails(${r.student_id}, '${attendanceDate}')">
        <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
        Leave details
      </div>`;
    } else if (r.status === 'OD') {
      detailsLink = `<div class="btn-detail-link" onclick="viewAttendanceDetails(${r.student_id}, '${attendanceDate}')">
        <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
        OD details
      </div>
      <div class="btn-detail-link" style="color:var(--primary);" onclick="openOdDocUploadModal(${r.student_id}, '${r.name.replace(/'/g, "\\'") }', '${r.roll_no}', '${attendanceDate}', '${attendanceSession}', '${(r.od_event_name||'').replace(/'/g,"\\'") }', '${r.od_type||'OD'}')">
        <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
        Upload OD Doc
      </div>`;
    }

    tr.innerHTML = `
      <td style="font-weight:700;color:var(--text-main);">${r.roll_no}</td>
      <td>${r.name}${detailsLink}</td>

      <td><span class="day-count">${presentDays}</span></td>

      <td><span class="day-count ${absentClass}">${absentDays}</span></td>

      <td class="att-pct-cell">
        <div class="att-pct-value ${pctClass}">${pct.toFixed(2)}%</div>
        <div class="att-progress-track">
          <div class="att-progress-fill ${pctClass}" style="width:${pctBarWidth}%"></div>
        </div>
        ${pctWarning}
      </td>

      <td>
        <span class="safe-leave-val ${safeLeaveClass}">${safeLeave}</span>
        ${leaveWarning}
      </td>

      <td>
        <div class="attendance-actions">
          <button class="btn-toggle ${pActive}" onclick="markAsPresent(${r.student_id})">Present</button>
          <button class="btn-toggle ${aActive}" onclick="openAbsentModal(${r.student_id}, '${r.name}', '${r.roll_no}')">Absent</button>
          <button class="btn-toggle ${oActive}" onclick="openODModal(${r.student_id}, '${r.name}', '${r.roll_no}')">OD</button>
        </div>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

function filterAttendanceTable(query) {
  const filtered = fullAttendanceList.filter(r =>
    r.name.toLowerCase().includes(query.toLowerCase()) ||
    r.roll_no.toLowerCase().includes(query.toLowerCase())
  );
  renderAttendanceTable(filtered);
}

async function markAsPresent(studentId) {
  const formData = new FormData();
  formData.append('student_id', studentId);
  formData.append('date', attendanceDate);
  formData.append('session', attendanceSession);
  formData.append('status', 'Present');

  try {
    const response = await fetch('/api/attendance', {
      method: 'POST',
      body: formData
    });
    if (!response.ok) throw new Error('Failed to record Present attendance.');
    showToast('Saved Present attendance.');
    loadAttendance();
  } catch (error) {
    showToast(error.message, 'error');
  }
}

async function handleBatchPresent() {
  const visibleStudentIds = fullAttendanceList.map(r => r.student_id);
  if (visibleStudentIds.length === 0) {
    showToast('No students registered to mark.', 'error');
    return;
  }
  
  try {
    const response = await fetch(`/api/attendance/batch-present?date=${attendanceDate}&session=${attendanceSession}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(visibleStudentIds)
    });
    if (!response.ok) throw new Error('Batch update failed.');
    showToast(`Successfully marked ${visibleStudentIds.length} students as Present.`);
    loadAttendance();
  } catch (error) {
    showToast(error.message, 'error');
  }
}

function openAbsentModal(studentId, name, roll) {
  document.getElementById('absent-student-id').value = studentId;
  document.getElementById('absent-student-info').textContent = `${name} (${roll})`;
  openModal('modal-absent');
}

async function handleSaveAbsent(e) {
  e.preventDefault();
  const studentId = document.getElementById('absent-student-id').value;
  const reason = document.getElementById('absent-reason').value;

  const formData = new FormData();
  formData.append('student_id', studentId);
  formData.append('date', attendanceDate);
  formData.append('session', attendanceSession);
  formData.append('status', 'Absent');
  formData.append('reason', reason);

  try {
    const response = await fetch('/api/attendance', {
      method: 'POST',
      body: formData
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || 'Save failed.');
    
    closeModal('modal-absent');
    showToast('Recorded Absent attendance.');
    loadAttendance();
  } catch (error) {
    showToast(error.message, 'error');
  }
}

function openODModal(studentId, name, roll) {
  document.getElementById('od-student-id').value = studentId;
  document.getElementById('od-student-info').textContent = `${name} (${roll})`;
  const oldThumb = document.getElementById('od-file-preview').parentNode.querySelector('.file-preview-thumbnail');
  if (oldThumb) oldThumb.remove();
  openModal('modal-od');
}

async function handleSaveOD(e) {
  e.preventDefault();
  const studentId = document.getElementById('od-student-id').value;
  const odType = document.getElementById('od-type').value;
  const eventName = document.getElementById('od-event').value;
  const place = document.getElementById('od-place').value;
  const fileInput = document.getElementById('od-file');

  if (fileInput.files.length === 0) {
    showToast('OD Requisition Letter upload is mandatory!', 'error');
    return;
  }

  const formData = new FormData();
  formData.append('student_id', studentId);
  formData.append('date', attendanceDate);
  formData.append('session', attendanceSession);
  formData.append('status', 'OD');
  formData.append('od_type', odType);
  formData.append('event_name', eventName);
  formData.append('place', place);
  formData.append('reason', '');
  formData.append('file', fileInput.files[0]);

  try {
    const response = await fetch('/api/attendance', {
      method: 'POST',
      body: formData
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || 'Save failed.');
    
    closeModal('modal-od');
    showToast('Recorded On-Duty attendance.');
    loadAttendance();
  } catch (error) {
    showToast(error.message, 'error');
  }
}

function viewAttendanceDetails(studentId, date) {
  const record = fullAttendanceList.find(r => r.student_id === studentId);
  if (!record) return;

  const title = document.getElementById('view-details-title');
  const fields = document.getElementById('view-details-fields');
  const docSection = document.getElementById('view-details-doc-section');
  const docPreviewContainer = document.getElementById('view-details-preview-container');

  title.textContent = `Attendance details: ${record.name}`;
  fields.innerHTML = '';
  docSection.style.display = 'none';
  docPreviewContainer.innerHTML = '';

  let letterPath = null;

  if (record.status === 'Absent') {
    fields.innerHTML = `
      <div class="info-row"><div class="info-label">Date</div><div class="info-value">${date}</div></div>
      <div class="info-row"><div class="info-label">Status</div><div class="info-value"><span class="badge badge-absent">Absent</span></div></div>
      <div class="info-row"><div class="info-label">Reason</div><div class="info-value">${record.absent_reason || 'Not specified'}</div></div>
    `;
    letterPath = record.leave_letter_path;
  } 
  else if (record.status === 'OD') {
    fields.innerHTML = `
      <div class="info-row"><div class="info-label">Date</div><div class="info-value">${date}</div></div>
      <div class="info-row"><div class="info-label">Status</div><div class="info-value"><span class="badge badge-od">${record.status} - ${record.od_type}</span></div></div>
      <div class="info-row"><div class="info-label">Event Name</div><div class="info-value">${record.od_event_name}</div></div>
      <div class="info-row"><div class="info-label">Place / Venue</div><div class="info-value">${record.od_place}</div></div>
    `;
    letterPath = record.od_letter_path;
  }

  if (letterPath) {
    docSection.style.display = 'block';
    fields.innerHTML += `
      <div class="info-row"><div class="info-label">File Link</div><div class="info-value"><a href="/${letterPath}" target="_blank">Download Letter</a></div></div>
    `;

    const ext = letterPath.split('.').pop().toLowerCase();
    if (ext === 'pdf') {
      docPreviewContainer.innerHTML = `<iframe src="/${letterPath}" style="width:100%; height:100%; border:none;"></iframe>`;
    } else if (['jpg', 'jpeg', 'png'].includes(ext)) {
      docPreviewContainer.innerHTML = `<img src="/${letterPath}" class="document-image-preview">`;
    }
  }

  openModal('modal-view-details');
}

// --- PANEL 3: STUDENT ACTIVITIES (CERTIFICATES) ---
async function loadActivities() {
  const students = await fetchStudents();
  renderActivitiesStudentList(students);
  
  if (selectedStudentForCertificates) {
    selectStudentForActivity(selectedStudentForCertificates.id);
  } else {
    document.getElementById('cert-panel-empty').style.display = 'flex';
    document.getElementById('cert-panel-active').style.display = 'none';
  }
}

function renderActivitiesStudentList(students) {
  const container = document.getElementById('activity-students-container');
  container.innerHTML = '';

  if (students.length === 0) {
    container.innerHTML = `<div style="text-align:center; padding: 1rem; color:var(--text-muted); font-size:0.8rem;">No students found.</div>`;
    return;
  }

  students.forEach(s => {
    const isSelected = selectedStudentForCertificates && selectedStudentForCertificates.id === s.id;
    const card = document.createElement('div');
    card.className = `student-card-item ${isSelected ? 'active' : ''}`;
    card.id = `act-student-${s.id}`;
    card.innerHTML = `
      <div class="student-card-name">${s.name}</div>
      <div class="student-card-roll">${s.roll_no} • ${s.year}</div>
    `;
    card.addEventListener('click', () => selectStudentForActivity(s.id));
    container.appendChild(card);
  });
}

function filterActivitiesStudentList(query) {
  const filtered = studentsList.filter(s => 
    s.name.toLowerCase().includes(query.toLowerCase()) || 
    s.roll_no.toLowerCase().includes(query.toLowerCase())
  );
  renderActivitiesStudentList(filtered);
}

async function selectStudentForActivity(studentId) {
  document.querySelectorAll('.student-card-item').forEach(c => c.classList.remove('active'));
  const card = document.getElementById(`act-student-${studentId}`);
  if (card) card.classList.add('active');

  const student = studentsList.find(s => s.id === studentId);
  if (!student) return;

  selectedStudentForCertificates = student;
  document.getElementById('cert-panel-empty').style.display = 'none';
  document.getElementById('cert-panel-active').style.display = 'block';

  document.getElementById('cert-student-name').textContent = student.name;
  document.getElementById('cert-student-roll').textContent = `Roll Number: ${student.roll_no} • ${student.year} • Sec ${student.section}`;

  loadStudentCertificates(studentId);
}

async function loadStudentCertificates(studentId) {
  const grid = document.getElementById('certificates-grid');
  grid.innerHTML = `<div style="grid-column: 1/-1; text-align:center; color:var(--text-muted); padding:2rem 0;">Loading certificates...</div>`;

  try {
    const response = await fetch(`/api/students/${studentId}/certificates`);
    if (!response.ok) throw new Error('Failed to load certificates.');
    const certificates = await response.json();
    
    grid.innerHTML = '';
    if (certificates.length === 0) {
      grid.innerHTML = `<div style="grid-column: 1/-1; text-align:center; color:var(--text-muted); padding:2rem 0;">
        <p>No activity certificates uploaded for this student.</p>
      </div>`;
      return;
    }

    certificates.forEach(c => {
      const ext = c.certificate_path.split('.').pop().toLowerCase();
      const isImg = ['jpg', 'jpeg', 'png'].includes(ext);
      
      let previewDiv = '';
      if (isImg) {
        previewDiv = `<img src="/${c.certificate_path}">`;
      } else {
        previewDiv = `
          <div class="cert-file-pdf-icon">
            <svg viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
          </div>`;
      }

      const card = document.createElement('div');
      card.className = 'certificate-card';
      card.innerHTML = `
        <div class="cert-file-preview">${previewDiv}</div>
        <div class="cert-details">
          <span class="cert-title" title="${c.event_name}">${c.event_name}</span>
          <span class="cert-category-badge">${c.event_category}</span>
          <span class="cert-date">Date: ${c.participation_date}</span>
          <div class="cert-actions">
            <a href="/${c.certificate_path}" target="_blank" class="cert-action-btn cert-btn-view">View File</a>
            <button class="cert-action-btn cert-btn-delete" onclick="handleDeleteCertificate(${c.id})">Delete</button>
          </div>
        </div>
      `;
      grid.appendChild(card);
    });

  } catch (error) {
    grid.innerHTML = `<div style="grid-column:1/-1; text-align:center; color:var(--color-absent); padding:2rem 0;">Error: ${error.message}</div>`;
  }
}

async function handleUploadCertificate(e) {
  e.preventDefault();
  if (!selectedStudentForCertificates) return;

  const eventName = document.getElementById('cert-event-name').value;
  const eventCat = document.getElementById('cert-event-cat').value;
  const participationDate = document.getElementById('cert-event-date').value;
  const fileInput = document.getElementById('cert-file');

  if (fileInput.files.length === 0) {
    showToast('Certificate file is required.', 'error');
    return;
  }

  const formData = new FormData();
  formData.append('event_name', eventName);
  formData.append('event_category', eventCat);
  formData.append('participation_date', participationDate);
  formData.append('file', fileInput.files[0]);

  try {
    const response = await fetch(`/api/students/${selectedStudentForCertificates.id}/certificates`, {
      method: 'POST',
      body: formData
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || 'Upload failed.');
    
    closeModal('modal-upload-cert');
    showToast('Certificate uploaded successfully.');
    loadStudentCertificates(selectedStudentForCertificates.id);
  } catch (error) {
    showToast(error.message, 'error');
  }
}

async function handleDeleteCertificate(certId) {
  if (!confirm('Are you sure you want to delete this certificate?')) return;
  
  try {
    const response = await fetch(`/api/certificates/${certId}`, {
      method: 'DELETE'
    });
    if (!response.ok) throw new Error('Delete call failed.');
    
    showToast('Deleted certificate.');
    if (selectedStudentForCertificates) {
      loadStudentCertificates(selectedStudentForCertificates.id);
    }
  } catch (error) {
    showToast(error.message, 'error');
  }
}

// --- PANEL 4: WEEKLY REPORTS ---
async function generateWeeklyReport() {
  reportStartDate = document.getElementById('report-start-date').value;
  reportEndDate = document.getElementById('report-end-date').value;

  if (!reportStartDate || !reportEndDate) {
    showToast('Please select both start and end dates.', 'error');
    return;
  }

  if (new Date(reportStartDate) > new Date(reportEndDate)) {
    showToast('Start date cannot be after end date.', 'error');
    return;
  }

  try {
    const response = await fetch(`/api/reports/weekly?start_date=${reportStartDate}&end_date=${reportEndDate}`);
    if (!response.ok) throw new Error('Failed to generate report.');
    const rData = await response.json();
    
    document.getElementById('report-display-area').style.display = 'block';
    document.getElementById('report-empty-state').style.display = 'none';

    // summary values
    document.getElementById('rep-total-students').textContent = rData.class_summary.total_students;
    document.getElementById('rep-present-days').textContent = rData.class_summary.present_count;
    document.getElementById('rep-absent-days').textContent = rData.class_summary.absent_count;
    document.getElementById('rep-od-days').textContent = rData.class_summary.od_count;

    // render absents
    const absentTbody = document.querySelector('#report-absents-table tbody');
    absentTbody.innerHTML = '';
    if (rData.absent_students.length === 0) {
      absentTbody.innerHTML = `<tr><td colspan="4" style="text-align:center; color:var(--text-muted); padding:1rem;">No absent records in this period.</td></tr>`;
    } else {
      rData.absent_students.forEach(ab => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td style="font-weight:700; color:var(--text-main);">${ab.roll_no}</td>
          <td>${ab.name}</td>
          <td>${ab.date}</td>
          <td>${ab.reason}</td>
        `;
        absentTbody.appendChild(tr);
      });
    }

    // render ods
    const odTbody = document.querySelector('#report-ods-table tbody');
    odTbody.innerHTML = '';
    if (rData.od_students.length === 0) {
      odTbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color:var(--text-muted); padding:1rem;">No OD records in this period.</td></tr>`;
    } else {
      rData.od_students.forEach(od => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
          <td style="font-weight:700; color:var(--text-main);">${od.roll_no}</td>
          <td>${od.name}</td>
          <td><span class="badge badge-od">${od.od_type}</span></td>
          <td>${od.date}</td>
          <td>${od.event_name}</td>
        `;
        odTbody.appendChild(tr);
      });
    }

    // render summaries
    const summaryTbody = document.querySelector('#report-summary-table tbody');
    summaryTbody.innerHTML = '';
    rData.student_summary.forEach(st => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td style="font-weight:700; color:var(--text-main);">${st.roll_no}</td>
        <td>${st.name}</td>
        <td>${st.present_days}</td>
        <td>${st.absent_days}</td>
        <td>${st.od_days}</td>
        <td style="font-weight:700; color:${st.percentage >= 75 ? 'var(--color-present)' : 'var(--color-absent)'};">${st.percentage}%</td>
      `;
      summaryTbody.appendChild(tr);
    });

  } catch (error) {
    showToast(error.message, 'error');
  }
}

function downloadReport(format) {
  if (!reportStartDate || !reportEndDate) {
    showToast('Please generate report first.', 'error');
    return;
  }
  const url = `/api/reports/weekly/download?start_date=${reportStartDate}&end_date=${reportEndDate}&format=${format}`;
  window.open(url, '_blank');
}

// --- INDIVIDUAL STUDENT REPORT ---
let indivReportAllStudents = [];
let indivSelectedStudentId = null;

async function loadReportsPanel() {
  document.getElementById('report-display-area').style.display = 'none';
  document.getElementById('report-empty-state').style.display = 'flex';
  // Populate the individual report student dropdown
  const students = await fetchStudents();
  indivReportAllStudents = students;
  populateIndivDropdown(students);
}

function populateIndivDropdown(students) {
  const select = document.getElementById('indiv-report-student-select');
  select.innerHTML = '<option value="">-- Choose a student --</option>';
  students.forEach(s => {
    const opt = document.createElement('option');
    opt.value = s.id;
    opt.textContent = `${s.roll_no} – ${s.name}`;
    select.appendChild(opt);
  });
  if (indivSelectedStudentId) {
    select.value = indivSelectedStudentId;
  }
}

function filterIndivReportDropdown(query) {
  const q = query.toLowerCase();
  const filtered = indivReportAllStudents.filter(s =>
    s.name.toLowerCase().includes(q) || s.roll_no.toLowerCase().includes(q)
  );
  populateIndivDropdown(filtered);
}

async function previewIndivReport() {
  const select = document.getElementById('indiv-report-student-select');
  const studentId = select.value;
  if (!studentId) {
    showToast('Please select a student first.', 'error');
    return;
  }
  indivSelectedStudentId = parseInt(studentId);

  try {
    const res = await fetch(`/api/reports/student/${studentId}`);
    if (!res.ok) throw new Error('Failed to fetch student report data.');
    const data = await res.json();

    const preview = document.getElementById('indiv-report-preview');
    preview.style.display = 'block';

    document.getElementById('indiv-preview-name').textContent = data.student.name;
    document.getElementById('indiv-preview-roll').textContent =
      `${data.student.roll_no} • ${data.student.year} • Sec ${data.student.section}`;

    const pct = data.stats.attendance_percentage;
    const badge = document.getElementById('indiv-preview-pct-badge');
    badge.textContent = `${pct}%`;
    badge.style.color = pct >= 85 ? 'var(--color-present)' : (pct >= 75 ? '#f97316' : 'var(--color-absent)');

    document.getElementById('indiv-preview-present').textContent = data.stats.present_days;
    document.getElementById('indiv-preview-absent').textContent = data.stats.absent_days;
    document.getElementById('indiv-preview-od').textContent = data.stats.od_days;
    document.getElementById('indiv-preview-safe-leave').textContent = data.stats.remaining_safe_leave;

    showToast(`Stats loaded for ${data.student.name}.`);
  } catch (err) {
    showToast(err.message, 'error');
  }
}

function downloadIndivReport() {
  const select = document.getElementById('indiv-report-student-select');
  const studentId = select.value;
  if (!studentId) {
    showToast('Please select a student first.', 'error');
    return;
  }
  const url = `/api/reports/student/${studentId}/download`;
  window.open(url, '_blank');
}

// --- OD DOCUMENT UPLOAD (converts OD → Present on doc upload) ---
function openOdDocUploadModal(studentId, studentName, studentRoll, date, session, odEventName, odType) {
  document.getElementById('od-doc-student-id').value = studentId;
  document.getElementById('od-doc-date').value = date;
  document.getElementById('od-doc-session').value = session;
  document.getElementById('od-doc-student-info').textContent = `${studentName} (${studentRoll})`;
  document.getElementById('od-doc-entry-info').textContent =
    `Date: ${date} | Session: ${session} | ${odType} — ${odEventName}`;

  // Clear previous file preview
  const preview = document.getElementById('od-doc-file-preview');
  preview.style.display = 'none';
  preview.innerHTML = '';
  const oldThumb = preview.parentNode.querySelector('.file-preview-thumbnail');
  if (oldThumb) oldThumb.remove();

  openModal('modal-od-upload-doc');
}

async function handleOdDocUpload(e) {
  e.preventDefault();

  const studentId = document.getElementById('od-doc-student-id').value;
  const date = document.getElementById('od-doc-date').value;
  const session = document.getElementById('od-doc-session').value;
  const fileInput = document.getElementById('od-doc-file');

  if (!fileInput.files.length) {
    showToast('Please select a document file to upload.', 'error');
    return;
  }

  const formData = new FormData();
  formData.append('student_id', studentId);
  formData.append('date', date);
  formData.append('session', session);
  formData.append('file', fileInput.files[0]);

  try {
    const res = await fetch('/api/attendance/od-upload-document', {
      method: 'POST',
      body: formData
    });
    const result = await res.json();
    if (!res.ok) throw new Error(result.detail || 'Upload failed.');

    closeModal('modal-od-upload-doc');
    showToast('OD document uploaded! Attendance automatically marked as Present.');
    loadAttendance();
  } catch (err) {
    showToast(err.message, 'error');
  }
}
