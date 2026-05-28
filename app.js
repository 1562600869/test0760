const API_BASE = '/api';
const ALLOWED_FONTS = ['楷书', '行书', '草书', '篆书', '隶书'];

async function apiGet(endpoint) {
    const res = await fetch(API_BASE + endpoint);
    return res.json();
}

async function apiPost(endpoint, data) {
    const res = await fetch(API_BASE + endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });
    const result = await res.json();
    if (!res.ok) {
        throw new Error(result.error || '请求失败');
    }
    return result;
}

async function apiDelete(endpoint) {
    const res = await fetch(API_BASE + endpoint, { method: 'DELETE' });
    return res.json();
}

function initTabs() {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const tabId = btn.dataset.tab;
            
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            
            btn.classList.add('active');
            document.getElementById(tabId).classList.add('active');
            
            if (tabId === 'progress') loadProgress();
            if (tabId === 'excellent') loadExcellentWorks();
        });
    });
}

function setTodayDate() {
    const today = new Date().toISOString().split('T')[0];
    document.querySelectorAll('input[type="date"]').forEach(input => {
        if (!input.value) input.value = today;
    });
}

async function loadStudents() {
    const students = await apiGet('/students');
    const tbody = document.querySelector('#students-table tbody');
    
    if (students.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty-state">暂无学员</td></tr>';
    } else {
        tbody.innerHTML = students.map(s => `
            <tr>
                <td>${s.id}</td>
                <td>${s.name}</td>
                <td>${s.age || '-'}</td>
                <td>${s.font_style || '-'}</td>
                <td>${s.enroll_date || '-'}</td>
                <td>
                    <button class="btn btn-danger" onclick="deleteStudent(${s.id})">删除</button>
                </td>
            </tr>
        `).join('');
    }
    
    updateStudentSelects(students);
}

function updateStudentSelects(students) {
    const options = students.map(s => `<option value="${s.id}">${s.name}</option>`).join('');
    document.querySelectorAll('.student-select').forEach(select => {
        const first = select.querySelector('option:first-child');
        select.innerHTML = first.outerHTML + options;
    });
}

async function deleteStudent(id) {
    if (confirm('确定删除该学员？相关的课时和作品也会被删除。')) {
        await apiDelete(`/students/${id}`);
        loadStudents();
        loadLessons();
        loadWorks();
    }
}

async function loadLessons() {
    const lessons = await apiGet('/lessons');
    const tbody = document.querySelector('#lessons-table tbody');
    
    if (lessons.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty-state">暂无课时记录</td></tr>';
    } else {
        tbody.innerHTML = lessons.map(l => `
            <tr>
                <td>${l.id}</td>
                <td>${l.student_name}</td>
                <td>${l.date}</td>
                <td>${l.duration}小时</td>
                <td>${l.comment || '-'}</td>
                <td>
                    <button class="btn btn-danger" onclick="deleteLesson(${l.id})">删除</button>
                </td>
            </tr>
        `).join('');
    }
}

async function deleteLesson(id) {
    if (confirm('确定删除该课时记录？')) {
        await apiDelete(`/lessons/${id}`);
        loadLessons();
    }
}

async function loadWorks() {
    const works = await apiGet('/works');
    const tbody = document.querySelector('#works-table tbody');
    
    if (works.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="empty-state">暂无作品记录</td></tr>';
    } else {
        tbody.innerHTML = works.map(w => {
            const scoreClass = w.score >= 90 ? 'score-high' : w.score >= 60 ? 'score-medium' : 'score-low';
            return `
            <tr>
                <td>${w.id}</td>
                <td>${w.student_name}</td>
                <td>${w.date}</td>
                <td>${w.work_name}</td>
                <td class="${scoreClass}">${w.score}</td>
                <td>${w.comment || '-'}</td>
                <td>
                    <button class="btn btn-danger" onclick="deleteWork(${w.id})">删除</button>
                </td>
            </tr>
        `}).join('');
    }
}

async function deleteWork(id) {
    if (confirm('确定删除该作品记录？')) {
        await apiDelete(`/works/${id}`);
        loadWorks();
    }
}

async function loadProgress() {
    const progress = await apiGet('/progress');
    const tbody = document.querySelector('#progress-table tbody');
    
    if (progress.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty-state">暂无数据</td></tr>';
    } else {
        tbody.innerHTML = progress.map(p => `
            <tr>
                <td>${p.name}</td>
                <td>${p.font_style || '-'}</td>
                <td>${p.enroll_date || '-'}</td>
                <td><strong>${p.total_hours}</strong> 小时</td>
                <td>${p.work_count} 件</td>
                <td><strong>${Math.round(p.avg_score * 10) / 10 || '-'}</strong> 分</td>
            </tr>
        `).join('');
    }
}

async function loadExcellentWorks() {
    const works = await apiGet('/excellent-works');
    const container = document.getElementById('excellent-works');
    
    if (works.length === 0) {
        container.innerHTML = '<div class="empty-state">本月暂无优秀作品</div>';
    } else {
        container.innerHTML = works.map(w => `
            <div class="excellent-card">
                <div class="work-name">${w.work_name}</div>
                <div class="student">👤 ${w.student_name}</div>
                <div class="score">⭐ ${w.score}分</div>
                <div class="date">📅 ${w.date}</div>
                ${w.comment ? `<div class="comment">💬 ${w.comment}</div>` : ''}
            </div>
        `).join('');
    }
}

function initForms() {
    document.getElementById('student-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = Object.fromEntries(new FormData(e.target));
        data.age = data.age ? parseInt(data.age) : null;

        if (data.font_style && !ALLOWED_FONTS.includes(data.font_style)) {
            alert(`学习字体必须是以下之一: ${ALLOWED_FONTS.join(', ')}`);
            return;
        }

        try {
            await apiPost('/students', data);
            e.target.reset();
            setTodayDate();
            loadStudents();
            alert('学员添加成功！');
        } catch (err) {
            alert(err.message);
        }
    });

    document.getElementById('lesson-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = Object.fromEntries(new FormData(e.target));
        data.student_id = parseInt(data.student_id);
        data.duration = parseFloat(data.duration);

        try {
            await apiPost('/lessons', data);
            e.target.reset();
            setTodayDate();
            loadLessons();
            alert('课时记录成功！');
        } catch (err) {
            alert(err.message);
        }
    });

    document.getElementById('work-form').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = Object.fromEntries(new FormData(e.target));
        data.student_id = parseInt(data.student_id);
        data.score = parseInt(data.score);

        if (isNaN(data.score) || data.score < 1 || data.score > 100) {
            alert('作品得分必须在 1 到 100 之间');
            return;
        }

        try {
            await apiPost('/works', data);
            e.target.reset();
            setTodayDate();
            loadWorks();
            alert('作品添加成功！');
        } catch (err) {
            alert(err.message);
        }
    });
}

async function init() {
    initTabs();
    setTodayDate();
    initForms();
    await loadStudents();
    await loadLessons();
    await loadWorks();
}

window.deleteStudent = deleteStudent;
window.deleteLesson = deleteLesson;
window.deleteWork = deleteWork;

document.addEventListener('DOMContentLoaded', init);
