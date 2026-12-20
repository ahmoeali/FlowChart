/**
 * editor.js
 * المحرر المرئي الذكي للأشكال (Smart Block Editor)
 * مصمم خصيصاً لطلاب 13-15 سنة لمنع الأخطاء الإملائية ومشكلة انعكاس رموز (< و >) مع اللغة العربية
 */

(function () {
    const COMMON_VARS = ['أ', 'ب', 'ج', 'س', 'ص', 'مجموع', 'عداد'];

    const OPERATORS = [
        { op: '+', label: '➕ جمع (+)', symbol: '+' },
        { op: '-', label: '➖ طرح (-)', symbol: '-' },
        { op: '*', label: '✖️ ضرب (×)', symbol: '×' },
        { op: '/', label: '➗ قسمة (÷)', symbol: '÷' },
        { op: 'assign', label: '🔢 قيمة ثابتة فقط (=)', symbol: '' }
    ];

    const COMPARATORS = [
        { cmp: '>', label: 'أكبر من', mathSymbol: '>' },
        { cmp: '<', label: 'أصغر من', mathSymbol: '<' },
        { cmp: '==', label: 'يساوي', mathSymbol: '=' },
        { cmp: '>=', label: 'أكبر أو يساوي', mathSymbol: '≥' },
        { cmp: '<=', label: 'أصغر أو يساوي', mathSymbol: '≤' },
        { cmp: '!=', label: 'لا يساوي', mathSymbol: '≠' }
    ];

    let activeEditingNode = null;
    let tempNodeData = null;

    // تحويل رمز العملية للعرض داخل الشكل
    function getOperatorSymbol(op) {
        const found = OPERATORS.find(o => o.op === op);
        return found ? found.symbol : op;
    }

    function getComparatorInfo(cmp) {
        return COMPARATORS.find(c => c.cmp === cmp) || COMPARATORS[0];
    }

    /**
     * توليد النص المعروض داخل الشكل الهندسي على اللوحة
     * مع مراعاة تنسيق الأرقام واتجاه المعادلات العربية
     */
    function formatNodeDisplayHTML(node) {
        const fmt = window.AppSettings ? window.AppSettings.formatNum : (x => x);
        const d = node.data || {};

        if (node.type === 'start') {
            return `<span>${d.label || 'بداية'}</span>`;
        }
        if (node.type === 'end') {
            return `<span>${d.label || 'نهاية'}</span>`;
        }
        if (node.type === 'connector') {
            return `<span>●</span>`;
        }
        if (node.type === 'input') {
            const vars = d.vars && d.vars.length ? d.vars : [{ name: 'أ', mode: 'fixed', value: 2 }];
            const lines = vars.map(v => {
                if (v.mode === 'prompt') {
                    return `اقرأ ${v.name}`;
                }
                return `${v.name}=${fmt(v.value)}`;
            });
            return `<div>إدخال<br>${lines.join('<br>')}</div>`;
        }
        if (node.type === 'process') {
            const target = d.targetVar || 'ج';
            const left = fmt(d.leftOperand ?? 'أ');
            const op = d.operator || '+';
            const right = fmt(d.rightOperand ?? 'ب');
            if (op === 'assign') {
                return `<div class="ltr-math">${target} = ${left}</div>`;
            }
            const sym = getOperatorSymbol(op);
            return `<div class="ltr-math">${target} = ${left} ${sym} ${right}</div>`;
        }
        if (node.type === 'decision') {
            const left = fmt(d.leftOperand ?? 'ج');
            const right = fmt(d.rightOperand ?? '10');
            const cmp = d.comparator || '>';
            return formatRtlComparisonHTML(left, cmp, right);
        }
        if (node.type === 'output') {
            if (d.outputType === 'text') {
                return `<div>اطبع<br>"${d.customText || 'نتيجة'}"</div>`;
            }
            return `<div>اطبع<br>${d.varName || 'ج'}</div>`;
        }
        return '';
    }

    /**
     * تنسيق المقارنة باللغة العربية بحيث يكون المتغير الأول على اليمين والطرف الثاني على اليسار،
     * وتكون فتحة رمز (أكبر من) متجهة دائماً نحو المتغير الأول على اليمين كما في الكتب المدرسية العربية.
     */
    function formatRtlComparisonHTML(firstRtl, cmp, secondRtl) {
        let ltrGlyph = '&lt;'; // في سياق LTR، الرمز < فتحته تتجه نحو اليمين (أي نحو المتغير العربي الأول!)
        switch (cmp) {
            case '>': ltrGlyph = '&lt;'; break;  // فتحة الرمز نحو اليمين (الأول أكبر من الثاني)
            case '<': ltrGlyph = '&gt;'; break;  // فتحة الرمز نحو اليسار (الأول أصغر من الثاني)
            case '>=': ltrGlyph = '≤'; break;    // فتحة الرمز نحو اليمين
            case '<=': ltrGlyph = '≥'; break;    // فتحة الرمز نحو اليسار
            case '==': ltrGlyph = '='; break;
            case '!=': ltrGlyph = '≠'; break;
        }
        return `<div dir="ltr" style="display:inline-block; unicode-bidi:bidi-override;"><span>${secondRtl}</span> ${ltrGlyph} <span>${firstRtl}</span></div>`;
    }

    // توليد نص المعادلة لسجل "العمليات" في القائمة اليسرى
    function formatProcessExpressionText(node) {
        const fmt = window.AppSettings ? window.AppSettings.formatNum : (x => x);
        const d = node.data || {};
        const target = d.targetVar || 'ج';
        const left = fmt(d.leftOperand ?? 'أ');
        const op = d.operator || '+';
        const right = fmt(d.rightOperand ?? 'ب');
        if (op === 'assign') {
            return `${target} = ${left}`;
        }
        const sym = getOperatorSymbol(op);
        return `${target} = ${left} ${sym} ${right}`;
    }

    // التبديل السريع للعملية بضغطة زر من فوق الشكل مباشرة (بدون فتح النافذة)
    function cycleNodeOperator(node) {
        if (node.type === 'process') {
            const order = ['+', '-', '*', '/'];
            const idx = order.indexOf(node.data.operator || '+');
            node.data.operator = order[(idx + 1) % order.length];
            return true;
        }
        if (node.type === 'decision') {
            const order = ['>', '<', '==', '>=', '<=', '!='];
            const idx = order.indexOf(node.data.comparator || '>');
            node.data.comparator = order[(idx + 1) % order.length];
            return true;
        }
        return false;
    }

    // فتح نافذة المحرر المرئي الذكي للشكل المحدد
    function openNodeEditor(node) {
        if (!node || node.type === 'connector') return;
        activeEditingNode = node;
        tempNodeData = JSON.parse(JSON.stringify(node.data || {}));

        const modal = document.getElementById('nodeEditorModal');
        const titleEl = document.getElementById('nodeEditorTitle');
        const bodyEl = document.getElementById('nodeEditorBody');

        bodyEl.innerHTML = '';

        if (node.type === 'start' || node.type === 'end') {
            titleEl.textContent = node.type === 'start' ? '🟢 تعديل شكل البداية' : '🔴 تعديل شكل النهاية';
            bodyEl.innerHTML = `
                <div class="editor-section">
                    <label class="editor-label">النص المكتوب داخل الشكل:</label>
                    <input type="text" id="editSimpleLabel" class="form-input" value="${tempNodeData.label || (node.type === 'start' ? 'بداية' : 'نهاية')}">
                </div>
            `;
        } else if (node.type === 'input') {
            titleEl.textContent = '📥 تعديل شكل الإدخال (قيم المتغيرات)';
            renderInputEditor(bodyEl);
        } else if (node.type === 'process') {
            titleEl.textContent = '🧮 المحرر الذكي للعملية الحسابية';
            renderProcessEditor(bodyEl);
        } else if (node.type === 'decision') {
            titleEl.textContent = '🔀 المحرر الذكي للقرار / الشرط';
            renderDecisionEditor(bodyEl);
        } else if (node.type === 'output') {
            titleEl.textContent = '📤 تعديل شكل الطباعة / الإخراج';
            renderOutputEditor(bodyEl);
        }

        modal.classList.add('open');
    }

    // 1. واجهة تحرير شكل الإدخال
    function renderInputEditor(container) {
        if (!tempNodeData.vars || !tempNodeData.vars.length) {
            tempNodeData.vars = [{ name: 'أ', mode: 'fixed', value: 2 }];
        }

        const wrapper = document.createElement('div');
        wrapper.style.display = 'flex';
        wrapper.style.flexDirection = 'column';
        wrapper.style.gap = '12px';

        const desc = document.createElement('p');
        desc.style.fontSize = '13px';
        desc.style.color = 'var(--text-secondary)';
        desc.textContent = 'حدد المتغيرات التي سيتم إدخالها في هذه الخطوة (يمكنك تحديد رقم ثابت أو جعل البرنامج يسأل الطالب عند التشغيل):';
        wrapper.appendChild(desc);

        const listEl = document.createElement('div');
        listEl.className = 'input-vars-list';
        wrapper.appendChild(listEl);

        function rebuildRows() {
            listEl.innerHTML = '';
            tempNodeData.vars.forEach((v, idx) => {
                const row = document.createElement('div');
                row.className = 'input-var-row';

                // اختيار اسم المتغير
                const varSelect = document.createElement('select');
                varSelect.className = 'form-select';
                const varOptions = [...new Set([...COMMON_VARS, v.name])];
                varOptions.forEach(vn => {
                    const opt = document.createElement('option');
                    opt.value = vn;
                    opt.textContent = `المتغير (${vn})`;
                    if (vn === v.name) opt.selected = true;
                    varSelect.appendChild(opt);
                });
                varSelect.addEventListener('change', () => {
                    v.name = varSelect.value;
                });

                // اختيار نوع الإدخال (قيمة محددة أم سؤال عند التشغيل)
                const modeSelect = document.createElement('select');
                modeSelect.className = 'form-select';
                modeSelect.innerHTML = `
                    <option value="fixed" ${v.mode !== 'prompt' ? 'selected' : ''}>قيمة محددة داخل الشكل (مثال: ${v.name}=2)</option>
                    <option value="prompt" ${v.mode === 'prompt' ? 'selected' : ''}>سؤال الطالب بنافذة عند التشغيل</option>
                `;

                // خانة الرقم
                const valInput = document.createElement('input');
                valInput.type = 'number';
                valInput.className = 'form-input';
                valInput.value = v.value ?? 0;
                valInput.disabled = v.mode === 'prompt';
                valInput.style.opacity = v.mode === 'prompt' ? '0.4' : '1';

                modeSelect.addEventListener('change', () => {
                    v.mode = modeSelect.value;
                    valInput.disabled = v.mode === 'prompt';
                    valInput.style.opacity = v.mode === 'prompt' ? '0.4' : '1';
                });

                valInput.addEventListener('input', () => {
                    v.value = parseFloat(valInput.value) || 0;
                });

                // زر حذف السطر
                const delBtn = document.createElement('button');
                delBtn.className = 'btn-secondary';
                delBtn.style.padding = '6px';
                delBtn.textContent = '🗑️';
                delBtn.title = 'حذف هذا المتغير';
                delBtn.disabled = tempNodeData.vars.length <= 1;
                delBtn.addEventListener('click', () => {
                    tempNodeData.vars.splice(idx, 1);
                    rebuildRows();
                });

                row.appendChild(varSelect);
                row.appendChild(modeSelect);
                row.appendChild(valInput);
                row.appendChild(delBtn);
                listEl.appendChild(row);
            });
        }

        rebuildRows();

        const actionsRow = document.createElement('div');
        actionsRow.style.display = 'flex';
        actionsRow.style.gap = '8px';

        const addVarBtn = document.createElement('button');
        addVarBtn.className = 'btn-secondary';
        addVarBtn.textContent = '➕ إضافة متغير آخر (مثل ب = 3)';
        addVarBtn.addEventListener('click', () => {
            const used = tempNodeData.vars.map(x => x.name);
            const nextVar = COMMON_VARS.find(c => !used.includes(c)) || 'س';
            tempNodeData.vars.push({ name: nextVar, mode: 'fixed', value: 3 });
            rebuildRows();
        });

        actionsRow.appendChild(addVarBtn);
        wrapper.appendChild(actionsRow);
        container.appendChild(wrapper);
    }

    // 2. واجهة تحرير العملية الحسابية
    function renderProcessEditor(container) {
        tempNodeData.targetVar = tempNodeData.targetVar || 'ج';
        tempNodeData.leftOperand = tempNodeData.leftOperand ?? 'أ';
        tempNodeData.operator = tempNodeData.operator || '+';
        tempNodeData.rightOperand = tempNodeData.rightOperand ?? 'ب';

        container.innerHTML = `
            <div class="equation-preview-box" id="processPreviewBox"></div>

            <div class="editor-section">
                <label class="editor-label">1️⃣ اختر المتغير الذي سنحفظ فيه النتيجة (قبل علامة =):</label>
                <div class="var-pills-row" id="targetVarPills"></div>
            </div>

            <div class="editor-section">
                <label class="editor-label">2️⃣ الطرف الأول من العملية (اختر متغيراً أو اكتب رقماً):</label>
                <div style="display:flex; gap:8px; align-items:center;">
                    <div class="var-pills-row" id="leftOpPills" style="flex:1;"></div>
                    <input type="text" id="leftOpInput" class="form-input" style="width:110px; text-align:center;" value="${tempNodeData.leftOperand}" placeholder="متغير أو رقم">
                </div>
            </div>

            <div class="editor-section">
                <label class="editor-label">3️⃣ اختر العملية الحسابية:</label>
                <div class="op-btn-grid" id="operatorGrid"></div>
            </div>

            <div class="editor-section" id="rightOpSection">
                <label class="editor-label">4️⃣ الطرف الثاني من العملية (اختر متغيراً أو اكتب رقماً):</label>
                <div style="display:flex; gap:8px; align-items:center;">
                    <div class="var-pills-row" id="rightOpPills" style="flex:1;"></div>
                    <input type="text" id="rightOpInput" class="form-input" style="width:110px; text-align:center;" value="${tempNodeData.rightOperand}" placeholder="متغير أو رقم">
                </div>
            </div>
        `;

        const previewBox = container.querySelector('#processPreviewBox');
        const targetPills = container.querySelector('#targetVarPills');
        const leftPills = container.querySelector('#leftOpPills');
        const leftInput = container.querySelector('#leftOpInput');
        const opGrid = container.querySelector('#operatorGrid');
        const rightSection = container.querySelector('#rightOpSection');
        const rightPills = container.querySelector('#rightOpPills');
        const rightInput = container.querySelector('#rightOpInput');

        function updatePreview() {
            const sym = getOperatorSymbol(tempNodeData.operator);
            if (tempNodeData.operator === 'assign') {
                previewBox.textContent = `${tempNodeData.targetVar} = ${tempNodeData.leftOperand}`;
                rightSection.style.display = 'none';
            } else {
                previewBox.textContent = `${tempNodeData.targetVar} = ${tempNodeData.leftOperand} ${sym} ${tempNodeData.rightOperand}`;
                rightSection.style.display = 'flex';
            }
        }

        // أزرار المتغير الهدف
        COMMON_VARS.forEach(v => {
            const btn = document.createElement('button');
            btn.className = `pill-btn ${tempNodeData.targetVar === v ? 'active' : ''}`;
            btn.textContent = v;
            btn.addEventListener('click', () => {
                tempNodeData.targetVar = v;
                targetPills.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                updatePreview();
            });
            targetPills.appendChild(btn);
        });

        // أزرار الطرف الأول
        ['أ', 'ب', 'ج', 'س', 'ص', '1', '2', '10'].forEach(item => {
            const btn = document.createElement('button');
            btn.className = `pill-btn ${String(tempNodeData.leftOperand) === item ? 'active' : ''}`;
            btn.textContent = item;
            btn.addEventListener('click', () => {
                tempNodeData.leftOperand = item;
                leftInput.value = item;
                leftPills.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                updatePreview();
            });
            leftPills.appendChild(btn);
        });

        leftInput.addEventListener('input', () => {
            tempNodeData.leftOperand = leftInput.value.trim() || '0';
            updatePreview();
        });

        // أزرار العمليات
        OPERATORS.forEach(item => {
            const btn = document.createElement('button');
            btn.className = `op-choice-btn ${tempNodeData.operator === item.op ? 'active' : ''}`;
            btn.textContent = item.label;
            btn.addEventListener('click', () => {
                tempNodeData.operator = item.op;
                opGrid.querySelectorAll('.op-choice-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                updatePreview();
            });
            opGrid.appendChild(btn);
        });

        // أزرار الطرف الثاني
        ['أ', 'ب', 'ج', 'س', 'ص', '1', '2', '3', '10'].forEach(item => {
            const btn = document.createElement('button');
            btn.className = `pill-btn ${String(tempNodeData.rightOperand) === item ? 'active' : ''}`;
            btn.textContent = item;
            btn.addEventListener('click', () => {
                tempNodeData.rightOperand = item;
                rightInput.value = item;
                rightPills.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                updatePreview();
            });
            rightPills.appendChild(btn);
        });

        rightInput.addEventListener('input', () => {
            tempNodeData.rightOperand = rightInput.value.trim() || '0';
            updatePreview();
        });

        updatePreview();
    }

    // 3. واجهة تحرير القرار / الشرط
    function renderDecisionEditor(container) {
        tempNodeData.leftOperand = tempNodeData.leftOperand ?? 'ج';
        tempNodeData.comparator = tempNodeData.comparator || '>';
        tempNodeData.rightOperand = tempNodeData.rightOperand ?? '10';

        container.innerHTML = `
            <div class="equation-preview-box" id="decisionPreviewBox" style="display:flex; flex-direction:column; gap:4px;">
                <div id="decisionMathPreview" style="font-size:22px;"></div>
                <div id="decisionArabicMeaning" style="font-size:13.5px; color:#15803d; font-weight:700;"></div>
            </div>

            <div class="editor-section">
                <label class="editor-label">1️⃣ الطرف الأول (المتغير الذي نتحقق منه):</label>
                <div style="display:flex; gap:8px; align-items:center;">
                    <div class="var-pills-row" id="decLeftPills" style="flex:1;"></div>
                    <input type="text" id="decLeftInput" class="form-input" style="width:110px; text-align:center;" value="${tempNodeData.leftOperand}">
                </div>
            </div>

            <div class="editor-section">
                <label class="editor-label">2️⃣ اختر نوع المقارنة (الشرط):</label>
                <div class="op-btn-grid" id="comparatorGrid"></div>
            </div>

            <div class="editor-section">
                <label class="editor-label">3️⃣ الطرف الثاني للمقارنة (متغير أو رقم):</label>
                <div style="display:flex; gap:8px; align-items:center;">
                    <div class="var-pills-row" id="decRightPills" style="flex:1;"></div>
                    <input type="text" id="decRightInput" class="form-input" style="width:110px; text-align:center;" value="${tempNodeData.rightOperand}">
                </div>
            </div>
        `;

        const mathPrev = container.querySelector('#decisionMathPreview');
        const arabicMean = container.querySelector('#decisionArabicMeaning');
        const leftPills = container.querySelector('#decLeftPills');
        const leftInput = container.querySelector('#decLeftInput');
        const cmpGrid = container.querySelector('#comparatorGrid');
        const rightPills = container.querySelector('#decRightPills');
        const rightInput = container.querySelector('#decRightInput');

        function updatePreview() {
            const cmpInfo = getComparatorInfo(tempNodeData.comparator);
            mathPrev.innerHTML = formatRtlComparisonHTML(tempNodeData.leftOperand, tempNodeData.comparator, tempNodeData.rightOperand);
            arabicMean.textContent = `المعنى: هل (${tempNodeData.leftOperand}) ${cmpInfo.label} (${tempNodeData.rightOperand}) ؟`;
        }

        COMMON_VARS.forEach(v => {
            const btn = document.createElement('button');
            btn.className = `pill-btn ${String(tempNodeData.leftOperand) === v ? 'active' : ''}`;
            btn.textContent = v;
            btn.addEventListener('click', () => {
                tempNodeData.leftOperand = v;
                leftInput.value = v;
                leftPills.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                updatePreview();
            });
            leftPills.appendChild(btn);
        });

        leftInput.addEventListener('input', () => {
            tempNodeData.leftOperand = leftInput.value.trim() || 'أ';
            updatePreview();
        });

        COMPARATORS.forEach(c => {
            const btn = document.createElement('button');
            btn.className = `op-choice-btn ${tempNodeData.comparator === c.cmp ? 'active' : ''}`;
            btn.textContent = `${c.label} (${c.mathSymbol})`;
            btn.addEventListener('click', () => {
                tempNodeData.comparator = c.cmp;
                cmpGrid.querySelectorAll('.op-choice-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                updatePreview();
            });
            cmpGrid.appendChild(btn);
        });

        ['أ', 'ب', 'ج', '0', '5', '10', '20', '50'].forEach(item => {
            const btn = document.createElement('button');
            btn.className = `pill-btn ${String(tempNodeData.rightOperand) === item ? 'active' : ''}`;
            btn.textContent = item;
            btn.addEventListener('click', () => {
                tempNodeData.rightOperand = item;
                rightInput.value = item;
                rightPills.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                updatePreview();
            });
            rightPills.appendChild(btn);
        });

        rightInput.addEventListener('input', () => {
            tempNodeData.rightOperand = rightInput.value.trim() || '0';
            updatePreview();
        });

        updatePreview();
    }

    // 4. واجهة تحرير الطباعة / الإخراج
    function renderOutputEditor(container) {
        tempNodeData.outputType = tempNodeData.outputType || 'var';
        tempNodeData.varName = tempNodeData.varName || 'ج';
        tempNodeData.customText = tempNodeData.customText || 'ناجح';

        container.innerHTML = `
            <div class="editor-section">
                <label class="editor-label">ماذا تريد أن يطبع البرنامج؟</label>
                <div style="display:flex; gap:10px;">
                    <button class="op-choice-btn ${tempNodeData.outputType === 'var' ? 'active' : ''}" id="btnOutTypeVar" style="flex:1;">📦 طباعة قيمة متغير (مثل: اطبع ج)</button>
                    <button class="op-choice-btn ${tempNodeData.outputType === 'text' ? 'active' : ''}" id="btnOutTypeText" style="flex:1;">💬 طباعة عبارة نصية</button>
                </div>
            </div>

            <div class="editor-section" id="outVarSection" style="display:${tempNodeData.outputType === 'var' ? 'flex' : 'none'};">
                <label class="editor-label">اختر المتغير المراد طباعة نتيجته:</label>
                <div class="var-pills-row" id="outVarPills"></div>
            </div>

            <div class="editor-section" id="outTextSection" style="display:${tempNodeData.outputType === 'text' ? 'flex' : 'none'};">
                <label class="editor-label">اكتب العبارة التي ستظهر على شاشة المخرجات:</label>
                <input type="text" id="outCustomTextInput" class="form-input" value="${tempNodeData.customText}" placeholder="مثال: ناجح">
            </div>
        `;

        const btnVar = container.querySelector('#btnOutTypeVar');
        const btnText = container.querySelector('#btnOutTypeText');
        const varSec = container.querySelector('#outVarSection');
        const textSec = container.querySelector('#outTextSection');
        const varPills = container.querySelector('#outVarPills');
        const textInput = container.querySelector('#outCustomTextInput');

        btnVar.addEventListener('click', () => {
            tempNodeData.outputType = 'var';
            btnVar.classList.add('active');
            btnText.classList.remove('active');
            varSec.style.display = 'flex';
            textSec.style.display = 'none';
        });

        btnText.addEventListener('click', () => {
            tempNodeData.outputType = 'text';
            btnText.classList.add('active');
            btnVar.classList.remove('active');
            textSec.style.display = 'flex';
            varSec.style.display = 'none';
        });

        COMMON_VARS.forEach(v => {
            const btn = document.createElement('button');
            btn.className = `pill-btn ${tempNodeData.varName === v ? 'active' : ''}`;
            btn.textContent = v;
            btn.addEventListener('click', () => {
                tempNodeData.varName = v;
                varPills.querySelectorAll('.pill-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
            });
            varPills.appendChild(btn);
        });

        textInput.addEventListener('input', () => {
            tempNodeData.customText = textInput.value;
        });
    }

    function initEditorModal() {
        const modal = document.getElementById('nodeEditorModal');
        const close = () => {
            modal.classList.remove('open');
            activeEditingNode = null;
        };

        document.getElementById('btnCloseNodeEditor').addEventListener('click', close);
        document.getElementById('btnCancelNodeEditor').addEventListener('click', close);

        document.getElementById('btnSaveNodeEditor').addEventListener('click', () => {
            if (!activeEditingNode) return;
            if (activeEditingNode.type === 'start' || activeEditingNode.type === 'end') {
                const inp = document.getElementById('editSimpleLabel');
                if (inp) tempNodeData.label = inp.value.trim() || (activeEditingNode.type === 'start' ? 'بداية' : 'نهاية');
            }
            activeEditingNode.data = JSON.parse(JSON.stringify(tempNodeData));
            if (window.FlowCanvas) {
                window.FlowCanvas.saveHistoryState();
                window.FlowCanvas.renderAll();
            }
            window.AppSettings.playSound('pop');
            window.AppSettings.showToast('تم تحديث الشكل بنجاح ✅', 'success', 2000);
            close();
        });
    }

    window.FlowEditor = {
        formatNodeDisplayHTML,
        formatProcessExpressionText,
        getComparatorInfo,
        cycleNodeOperator,
        openNodeEditor,
        initEditorModal
    };
})();
