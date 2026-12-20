/**
 * settings.js
 * إدارة الإعدادات العامة للطالب وإعدادات المعلم المحمية بكلمة سر (الافتراضية: FlowChart)
 */

(function () {
    const STORAGE_KEY = 'flowchart_school_settings_v1';
    const STUDENT_KEY = 'flowchart_student_info_v1';

    const DEFAULT_COLORS = {
        start: '#10b981',
        end: '#f43f5e',
        input: '#0ea5e9',
        process: '#6366f1',
        decision: '#f59e0b',
        output: '#14b8a6',
        connector: '#64748b'
    };

    const DEFAULT_SETTINGS = {
        theme: 'light', // 'light' | 'dark' | 'projector'
        gridMode: 'both', // 'both' | 'show' | 'none'
        fontFamily: "'Segoe UI', 'Tajawal', 'Cairo', Tahoma, sans-serif",
        fontSize: '16px',
        shapeTextColor: '#0f172a',
        colors: { ...DEFAULT_COLORS },
        // إعدادات المعلم الحساسة
        teacherPassword: 'FlowChart',
        schoolName: 'مختبر الحاسوب المدرسي — المرحلة الإعدادية',
        githubUrl: '',
        numeralFormat: 'western', // 'western' (123) | 'eastern' (١٢٣)
        maxLoopSteps: 60,
        lockStudentColors: false,
        muteAudio: false
    };

    let currentSettings = loadSettings();
    let studentInfo = loadStudentInfo();
    let teacherUnlockedSession = false;
    let audioCtx = null;

    function loadSettings() {
        try {
            const raw = localStorage.getItem(STORAGE_KEY);
            if (!raw) return JSON.parse(JSON.stringify(DEFAULT_SETTINGS));
            const parsed = JSON.parse(raw);
            return {
                ...DEFAULT_SETTINGS,
                ...parsed,
                colors: { ...DEFAULT_COLORS, ...(parsed.colors || {}) }
            };
        } catch (e) {
            return JSON.parse(JSON.stringify(DEFAULT_SETTINGS));
        }
    }

    function saveSettingsToStorage() {
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(currentSettings));
        } catch (e) {
            console.warn('Could not save settings to localStorage', e);
        }
        // مزامنة الإعدادات مع ملف القرص الصلب عند التشغيل عبر التطبيق التنفيذي (.exe)
        if (window.location.protocol.startsWith('http')) {
            fetch('/api/config', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(currentSettings)
            }).catch(() => {});
        }
    }

    function syncSettingsFromDesktopServer() {
        if (!window.location.protocol.startsWith('http')) return;
        fetch('/api/config')
            .then(r => r.ok ? r.json() : null)
            .then(data => {
                if (data && Object.keys(data).length > 0) {
                    currentSettings = {
                        ...DEFAULT_SETTINGS,
                        ...currentSettings,
                        ...data,
                        colors: { ...DEFAULT_COLORS, ...(data.colors || currentSettings.colors || {}) }
                    };
                    localStorage.setItem(STORAGE_KEY, JSON.stringify(currentSettings));
                    applySettingsToDOM();
                }
            })
            .catch(() => {});
    }

    function loadStudentInfo() {
        try {
            const raw = localStorage.getItem(STUDENT_KEY);
            if (!raw) return { name: '', className: '', projectTitle: 'مخطط انسيابي' };
            return JSON.parse(raw);
        } catch (e) {
            return { name: '', className: '', projectTitle: 'مخطط انسيابي' };
        }
    }

    function saveStudentInfoToStorage() {
        try {
            localStorage.setItem(STUDENT_KEY, JSON.stringify(studentInfo));
        } catch (e) {}
    }

    // تطبيق الإعدادات على عناصر الصفحة ومتغيرات CSS
    function applySettingsToDOM() {
        const root = document.documentElement;
        const body = document.body;

        body.classList.remove('theme-dark', 'theme-projector');
        if (currentSettings.theme === 'dark') {
            body.classList.add('theme-dark');
        } else if (currentSettings.theme === 'projector') {
            body.classList.add('theme-projector');
        }

        // الشبكة
        const canvasPanel = document.getElementById('canvasPanel');
        if (canvasPanel) {
            if (currentSettings.gridMode === 'none') {
                canvasPanel.classList.remove('show-grid');
            } else {
                canvasPanel.classList.add('show-grid');
            }
        }

        // الخطوط والألوان
        root.style.setProperty('--shape-font-family', currentSettings.fontFamily);
        root.style.setProperty('--shape-font-size', currentSettings.fontSize);
        root.style.setProperty('--shape-text-color', currentSettings.shapeTextColor);

        root.style.setProperty('--color-start', currentSettings.colors.start);
        root.style.setProperty('--color-end', currentSettings.colors.end);
        root.style.setProperty('--color-input', currentSettings.colors.input);
        root.style.setProperty('--color-process', currentSettings.colors.process);
        root.style.setProperty('--color-decision', currentSettings.colors.decision);
        root.style.setProperty('--color-output', currentSettings.colors.output);

        // اسم المدرسة ورابط GitHub
        const schoolSub = document.getElementById('schoolSubtitle');
        if (schoolSub) {
            schoolSub.textContent = currentSettings.schoolName || DEFAULT_SETTINGS.schoolName;
        }

        const githubAnchor = document.getElementById('githubAnchor');
        if (githubAnchor) {
            if (currentSettings.githubUrl && currentSettings.githubUrl.trim() !== '') {
                githubAnchor.href = currentSettings.githubUrl.trim();
                githubAnchor.style.display = 'inline';
            } else {
                githubAnchor.style.display = 'none';
            }
        }

        // تحديث شارة الطالب
        updateStudentBadgeUI();

        // إعادة رسم الأشكال لتطبيق الألوان الجديدة فوراً
        if (window.FlowCanvas && typeof window.FlowCanvas.renderAll === 'function') {
            window.FlowCanvas.renderAll();
        }
    }

    function updateStudentBadgeUI() {
        const badgeText = document.getElementById('studentBadgeText');
        if (!badgeText) return;
        if (studentInfo.name && studentInfo.name.trim() !== '') {
            const cls = studentInfo.className ? ` (${studentInfo.className})` : '';
            badgeText.textContent = `${studentInfo.name}${cls}`;
        } else {
            badgeText.textContent = 'اسم الطالب: اضغط هنا للتسجيل';
        }
    }

    // تحويل الأرقام حسب إعداد المعلم (123 أو ١٢٣)
    function formatNum(val) {
        if (val === null || val === undefined) return '';
        const str = String(val);
        if (currentSettings.numeralFormat !== 'eastern') {
            return str;
        }
        const easternDigits = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];
        return str.replace(/[0-9]/g, d => easternDigits[Number(d)]);
    }

    // مؤثرات صوتية خفيفة ومبهجة بدون ملفات خارجية (Web Audio API)
    function playSound(type) {
        if (currentSettings.muteAudio) return;
        try {
            if (!audioCtx) {
                const AudioContextClass = window.AudioContext || window.webkitAudioContext;
                if (!AudioContextClass) return;
                audioCtx = new AudioContextClass();
            }
            if (audioCtx.state === 'suspended') {
                audioCtx.resume();
            }
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            osc.connect(gain);
            gain.connect(audioCtx.destination);

            const now = audioCtx.currentTime;
            if (type === 'step') {
                osc.type = 'sine';
                osc.frequency.setValueAtTime(520, now);
                osc.frequency.exponentialRampToValueAtTime(660, now + 0.08);
                gain.gain.setValueAtTime(0.06, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.09);
                osc.start(now);
                osc.stop(now + 0.09);
            } else if (type === 'pop') {
                osc.type = 'triangle';
                osc.frequency.setValueAtTime(400, now);
                osc.frequency.exponentialRampToValueAtTime(580, now + 0.06);
                gain.gain.setValueAtTime(0.05, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.07);
                osc.start(now);
                osc.stop(now + 0.07);
            } else if (type === 'success') {
                osc.type = 'sine';
                osc.frequency.setValueAtTime(523.25, now); // C5
                osc.frequency.setValueAtTime(659.25, now + 0.09); // E5
                osc.frequency.setValueAtTime(783.99, now + 0.18); // G5
                gain.gain.setValueAtTime(0.08, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
                osc.start(now);
                osc.stop(now + 0.35);
            } else if (type === 'error') {
                osc.type = 'sawtooth';
                osc.frequency.setValueAtTime(220, now);
                osc.frequency.setValueAtTime(180, now + 0.12);
                gain.gain.setValueAtTime(0.06, now);
                gain.gain.exponentialRampToValueAtTime(0.001, now + 0.25);
                osc.start(now);
                osc.stop(now + 0.25);
            }
        } catch (e) {}
    }

    // إظهار تنبيه لطيف باللغة العربية
    function showToast(message, type = 'info', duration = 3600) {
        const container = document.getElementById('toastContainer');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `friendly-toast ${type}`;
        const icon = type === 'success' ? '🎉' : (type === 'error' ? '⚠️' : '💡');
        toast.innerHTML = `<span>${icon}</span><span>${message}</span>`;
        container.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(10px)';
            toast.style.transition = 'all 0.25s ease';
            setTimeout(() => toast.remove(), 260);
        }, duration);
    }

    // تهيئة نوافذ الإعدادات وبيانات الطالب
    function initSettingsUI() {
        applySettingsToDOM();
        syncSettingsFromDesktopServer();

        const settingsModal = document.getElementById('settingsModal');
        const btnSettings = document.getElementById('btnSettings');
        const btnCloseSettings = document.getElementById('btnCloseSettings');
        const btnSaveSettings = document.getElementById('btnSaveSettings');

        const tabStudent = document.getElementById('tabBtnStudentSettings');
        const tabTeacher = document.getElementById('tabBtnTeacherSettings');
        const paneStudent = document.getElementById('studentSettingsPane');
        const paneTeacher = document.getElementById('teacherSettingsPane');

        function populateSettingsForm() {
            document.getElementById('setTheme').value = currentSettings.theme;
            document.getElementById('setGrid').value = currentSettings.gridMode;
            document.getElementById('setFontFamily').value = currentSettings.fontFamily;
            document.getElementById('setFontSize').value = currentSettings.fontSize;
            document.getElementById('setShapeTextColor').value = currentSettings.shapeTextColor;

            document.getElementById('colStart').value = currentSettings.colors.start;
            document.getElementById('colEnd').value = currentSettings.colors.end;
            document.getElementById('colInput').value = currentSettings.colors.input;
            document.getElementById('colProcess').value = currentSettings.colors.process;
            document.getElementById('colDecision').value = currentSettings.colors.decision;
            document.getElementById('colOutput').value = currentSettings.colors.output;

            // التحقق من قفل المعلم للألوان والخطوط
            const customGroup = document.getElementById('customColorsAndFontsGroup');
            const notice = document.getElementById('studentCustomizationNotice');
            if (currentSettings.lockStudentColors && !teacherUnlockedSession) {
                customGroup.style.opacity = '0.45';
                customGroup.style.pointerEvents = 'none';
                notice.style.display = 'block';
            } else {
                customGroup.style.opacity = '1';
                customGroup.style.pointerEvents = 'auto';
                notice.style.display = 'none';
            }

            // حقول المعلم
            document.getElementById('setSchoolName').value = currentSettings.schoolName;
            document.getElementById('setGithubUrl').value = currentSettings.githubUrl;
            document.getElementById('setNumeralFormat').value = currentSettings.numeralFormat;
            document.getElementById('setMaxLoopSteps').value = currentSettings.maxLoopSteps;
            document.getElementById('setLockStudentColors').checked = !!currentSettings.lockStudentColors;
            document.getElementById('setMuteAudio').checked = !!currentSettings.muteAudio;
        }

        btnSettings.addEventListener('click', () => {
            populateSettingsForm();
            // افتح على التبويب الأول دائماً
            tabStudent.click();
            settingsModal.classList.add('open');
        });

        btnCloseSettings.addEventListener('click', () => {
            settingsModal.classList.remove('open');
        });

        tabStudent.addEventListener('click', () => {
            tabStudent.classList.add('active');
            tabTeacher.classList.remove('active');
            paneStudent.style.display = 'flex';
            paneTeacher.style.display = 'none';
            populateSettingsForm();
        });

        tabTeacher.addEventListener('click', () => {
            tabTeacher.classList.add('active');
            tabStudent.classList.remove('active');
            paneStudent.style.display = 'none';
            paneTeacher.style.display = 'flex';

            const lockBox = document.getElementById('teacherLockBox');
            const unlockedContent = document.getElementById('teacherUnlockedContent');
            const pwdInput = document.getElementById('teacherPasswordInput');
            const errSpan = document.getElementById('teacherPasswordError');

            errSpan.style.display = 'none';
            pwdInput.value = '';

            if (teacherUnlockedSession) {
                lockBox.style.display = 'none';
                unlockedContent.style.display = 'flex';
            } else {
                lockBox.style.display = 'flex';
                unlockedContent.style.display = 'none';
                setTimeout(() => pwdInput.focus(), 80);
            }
        });

        // فتح قفل المعلم
        const btnUnlockTeacher = document.getElementById('btnUnlockTeacher');
        const teacherPasswordInput = document.getElementById('teacherPasswordInput');

        function attemptUnlockTeacher() {
            const entered = teacherPasswordInput.value;
            if (entered === currentSettings.teacherPassword) {
                teacherUnlockedSession = true;
                document.getElementById('teacherLockBox').style.display = 'none';
                document.getElementById('teacherUnlockedContent').style.display = 'flex';
                document.getElementById('teacherPasswordError').style.display = 'none';
                showToast('مرحباً أستاذ! تم فتح إعدادات المعلم بنجاح 🔓', 'success');
            } else {
                document.getElementById('teacherPasswordError').style.display = 'block';
                playSound('error');
            }
        }

        btnUnlockTeacher.addEventListener('click', attemptUnlockTeacher);
        teacherPasswordInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') attemptUnlockTeacher();
        });

        // تغيير كلمة سر المعلم
        document.getElementById('btnChangeTeacherPassword').addEventListener('click', () => {
            const newPwd = document.getElementById('newTeacherPassword').value.trim();
            if (!newPwd) {
                showToast('يرجى كتابة كلمة السر الجديدة أولاً', 'error');
                return;
            }
            currentSettings.teacherPassword = newPwd;
            saveSettingsToStorage();
            document.getElementById('newTeacherPassword').value = '';
            showToast('تم تحديث كلمة سر المعلم بنجاح! 🔑', 'success');
        });

        // إضافة المخطط الحالي إلى قائمة الأمثلة الجاهزة
        document.getElementById('btnAddCustomExample').addEventListener('click', () => {
            const titleInput = document.getElementById('customExampleTitle');
            const title = titleInput.value.trim();
            if (!title) {
                showToast('يرجى كتابة اسم للتمرين الجديد أولاً', 'error');
                return;
            }
            if (window.FlowExamples && window.FlowCanvas) {
                const graphData = window.FlowCanvas.exportGraphData();
                window.FlowExamples.addTeacherExample(title, graphData);
                titleInput.value = '';
                showToast(`تمت إضافة "${title}" إلى قائمة الأمثلة الجاهزة للطلاب! 📚`, 'success');
            }
        });

        // استعادة الألوان الافتراضية
        document.getElementById('btnResetDefaultColors').addEventListener('click', () => {
            document.getElementById('colStart').value = DEFAULT_COLORS.start;
            document.getElementById('colEnd').value = DEFAULT_COLORS.end;
            document.getElementById('colInput').value = DEFAULT_COLORS.input;
            document.getElementById('colProcess').value = DEFAULT_COLORS.process;
            document.getElementById('colDecision').value = DEFAULT_COLORS.decision;
            document.getElementById('colOutput').value = DEFAULT_COLORS.output;
            document.getElementById('setShapeTextColor').value = DEFAULT_SETTINGS.shapeTextColor;
            document.getElementById('setFontSize').value = DEFAULT_SETTINGS.fontSize;
            showToast('تمت استعادة الألوان الأصلية للأشكال 🎨', 'info');
        });

        // حفظ الإعدادات
        btnSaveSettings.addEventListener('click', () => {
            currentSettings.theme = document.getElementById('setTheme').value;
            currentSettings.gridMode = document.getElementById('setGrid').value;

            if (!currentSettings.lockStudentColors || teacherUnlockedSession) {
                currentSettings.fontFamily = document.getElementById('setFontFamily').value;
                currentSettings.fontSize = document.getElementById('setFontSize').value;
                currentSettings.shapeTextColor = document.getElementById('setShapeTextColor').value;

                currentSettings.colors.start = document.getElementById('colStart').value;
                currentSettings.colors.end = document.getElementById('colEnd').value;
                currentSettings.colors.input = document.getElementById('colInput').value;
                currentSettings.colors.process = document.getElementById('colProcess').value;
                currentSettings.colors.decision = document.getElementById('colDecision').value;
                currentSettings.colors.output = document.getElementById('colOutput').value;
            }

            if (teacherUnlockedSession) {
                currentSettings.schoolName = document.getElementById('setSchoolName').value.trim() || DEFAULT_SETTINGS.schoolName;
                currentSettings.githubUrl = document.getElementById('setGithubUrl').value.trim();
                currentSettings.numeralFormat = document.getElementById('setNumeralFormat').value;
                currentSettings.maxLoopSteps = Math.max(10, parseInt(document.getElementById('setMaxLoopSteps').value, 10) || 60);
                currentSettings.lockStudentColors = document.getElementById('setLockStudentColors').checked;
                currentSettings.muteAudio = document.getElementById('setMuteAudio').checked;
            }

            saveSettingsToStorage();
            applySettingsToDOM();
            settingsModal.classList.remove('open');
            showToast('تم حفظ الإعدادات وتطبيقها بنجاح ✅', 'success');
        });

        // نافذة بيانات الطالب
        const studentModal = document.getElementById('studentInfoModal');
        document.getElementById('btnStudentInfo').addEventListener('click', () => {
            document.getElementById('inputStudentName').value = studentInfo.name || '';
            document.getElementById('inputStudentClass').value = studentInfo.className || '';
            document.getElementById('inputProjectTitle').value = studentInfo.projectTitle || 'مخطط انسيابي';
            studentModal.classList.add('open');
            setTimeout(() => document.getElementById('inputStudentName').focus(), 80);
        });

        const closeStudentModal = () => studentModal.classList.remove('open');
        document.getElementById('btnCloseStudentInfo').addEventListener('click', closeStudentModal);
        document.getElementById('btnCancelStudentInfo').addEventListener('click', closeStudentModal);

        document.getElementById('btnSaveStudentInfo').addEventListener('click', () => {
            studentInfo.name = document.getElementById('inputStudentName').value.trim();
            studentInfo.className = document.getElementById('inputStudentClass').value.trim();
            studentInfo.projectTitle = document.getElementById('inputProjectTitle').value.trim() || 'مخطط انسيابي';
            saveStudentInfoToStorage();
            updateStudentBadgeUI();
            closeStudentModal();
            showToast('تم حفظ بيانات الطالب بنجاح 🧑‍🎓', 'success');
        });
    }

    window.AppSettings = {
        get: () => currentSettings,
        getStudentInfo: () => studentInfo,
        setStudentInfo: (info) => {
            studentInfo = { ...studentInfo, ...info };
            saveStudentInfoToStorage();
            updateStudentBadgeUI();
        },
        formatNum,
        playSound,
        showToast,
        initSettingsUI
    };
})();
