/**
 * executor.js
 * محرك التنفيذ البطيء والخطوي للمخطط الانسيابي
 * يقوم بتشغيل المخطط خطوة بخطوة، تحريك النقطة المضيئة على الأسهم،
 * وتحديث لوحة (العمليات، النواتج، القيم الحالية، وشاشة الطباعة)
 */

(function () {
    // لوحة ألوان مميزة لتلوين كل خطوة منفذة في المخطط كما طلب المعلم
    const STEP_HIGHLIGHT_COLORS = [
        '#fef08a', // أصفر مشرق
        '#bae6fd', // سماوي فاتح
        '#ddd6fe', // بنفسجي فاتح
        '#bbf7d0', // أخضر نعناعي
        '#fed7aa', // برتقالي خوخي
        '#fbcfe8'  // وردي ناعم
    ];

    let state = {
        status: 'idle', // 'idle' | 'running' | 'paused' | 'waiting_input' | 'completed' | 'error'
        currentNodeId: null,
        variables: {},
        lastUpdatedVar: null,
        operationsLog: [], // [{ num, nodeId, text }]
        resultsLog: [],    // [{ num, nodeId, text }]
        printedLines: [],
        calcCounter: 0,
        transitionCount: 0,
        timerId: null,
        isAnimatingArrow: false
    };

    function getSpeedDelayMs() {
        const slider = document.getElementById('speedSlider');
        const val = slider ? parseInt(slider.value, 10) : 3;
        // 1 = بطيء جداً (1700ms)، 3 = متوسط (1000ms)، 5 = سريع (420ms)
        const map = { 1: 1700, 2: 1350, 3: 1000, 4: 680, 5: 400 };
        return map[val] || 1000;
    }

    function setStatusBanner(emoji, text, mode = '') {
        const pill = document.getElementById('executionStatusPill');
        const em = document.getElementById('statusEmoji');
        const tx = document.getElementById('statusText');
        if (!pill || !em || !tx) return;
        pill.className = 'status-pill ' + mode;
        em.textContent = emoji;
        tx.textContent = text;
    }

    // فحص المخطط قبل التشغيل وتنبيه الطالب بلغة عربية لطيفة
    function validateGraph(graph) {
        const nodes = graph.nodes || [];
        const conns = graph.connections || [];

        const startNodes = nodes.filter(n => n.type === 'start');
        if (startNodes.length === 0) {
            return { ok: false, msg: 'تنبيه لطيف: لا يوجد شكل (بداية) في المخطط! اسحب شكل البداية من اليمين.' };
        }
        if (startNodes.length > 1) {
            return { ok: false, msg: 'يوجد أكثر من شكل (بداية)! يجب أن يحتوي المخطط على بداية واحدة فقط.', nodeId: startNodes[1].id };
        }

        const endNodes = nodes.filter(n => n.type === 'end');
        if (endNodes.length === 0) {
            return { ok: false, msg: 'تنبيه لطيف: نسيت إضافة شكل (نهاية) في آخر المخطط!' };
        }

        const startOut = conns.find(c => c.from === startNodes[0].id);
        if (!startOut) {
            return { ok: false, msg: 'شكل (البداية) غير موصل بأي سهم! اسحب سهماً من النقطة أسفل البداية.', nodeId: startNodes[0].id };
        }

        return { ok: true, startNode: startNodes[0] };
    }

    // قراءة قيمة طرف في معادلة أو شرط (رقم مباشر أو اسم متغير)
    function evaluateOperand(operandStr) {
        const str = String(operandStr).trim();
        // تحويل الأرقام الشرقية إن وجدت إلى غربية للحساب
        const normalized = str.replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d));
        const num = Number(normalized);
        if (!isNaN(num) && normalized !== '') {
            return { ok: true, value: num };
        }
        if (Object.prototype.hasOwnProperty.call(state.variables, str)) {
            return { ok: true, value: Number(state.variables[str]) };
        }
        return {
            ok: false,
            msg: `المتغير (${str}) ليس له قيمة في الذاكرة بعد! هل نسيت إضافته في شكل (إدخال)؟`
        };
    }

    // تحديث الواجهة اليسرى (العمليات، النواتج، القيم الحالية، شاشة الطباعة)
    function renderMonitorPanels() {
        const fmt = window.AppSettings ? window.AppSettings.formatNum : (x => x);

        const opsContainer = document.getElementById('operationsList');
        const resContainer = document.getElementById('resultsList');
        const varsContainer = document.getElementById('currentVarsList');
        const screenBox = document.getElementById('screenOutputBox');

        document.getElementById('opsCountBadge').textContent = fmt(state.operationsLog.length);
        document.getElementById('resultsCountBadge').textContent = fmt(state.resultsLog.length);

        // 1. العمليات
        if (state.operationsLog.length === 0) {
            opsContainer.innerHTML = `<div class="empty-placeholder">ستظهر المعادلات المنفذة هنا بالترتيب عند الضغط على (تشغيل ▶️)</div>`;
        } else {
            opsContainer.innerHTML = '';
            state.operationsLog.forEach((item, idx) => {
                const row = document.createElement('div');
                const isLatest = idx === state.operationsLog.length - 1;
                row.className = `trace-row ${isLatest ? 'latest-step' : ''}`;
                row.innerHTML = `
                    <span class="trace-step-num">${fmt(item.num)}</span>
                    <span class="trace-step-expr">${item.text}</span>
                `;
                row.addEventListener('click', () => {
                    if (window.FlowCanvas) window.FlowCanvas.selectNode(item.nodeId);
                });
                opsContainer.appendChild(row);
            });
            opsContainer.scrollTop = opsContainer.scrollHeight;
        }

        // 2. النواتج
        if (state.resultsLog.length === 0) {
            resContainer.innerHTML = `<div class="empty-placeholder">ستظهر نتائج كل عملية حسابية هنا خطوة بخطوة</div>`;
        } else {
            resContainer.innerHTML = '';
            state.resultsLog.forEach((item, idx) => {
                const row = document.createElement('div');
                const isLatest = idx === state.resultsLog.length - 1;
                row.className = `trace-row ${isLatest ? 'latest-step' : ''}`;
                row.innerHTML = `
                    <span class="trace-step-num">${fmt(item.num)}</span>
                    <span class="trace-step-expr">${item.text}</span>
                `;
                row.addEventListener('click', () => {
                    if (window.FlowCanvas) window.FlowCanvas.selectNode(item.nodeId);
                });
                resContainer.appendChild(row);
            });
            resContainer.scrollTop = resContainer.scrollHeight;
        }

        // 3. القيم الحالية
        const varKeys = Object.keys(state.variables);
        if (varKeys.length === 0) {
            varsContainer.innerHTML = `<div class="empty-placeholder">لا توجد متغيرات في الذاكرة بعد</div>`;
        } else {
            varsContainer.innerHTML = '';
            varKeys.forEach(k => {
                const val = state.variables[k];
                const item = document.createElement('div');
                const isUpdated = state.lastUpdatedVar === k;
                item.className = `var-row-item ${isUpdated ? 'updated' : ''}`;
                item.innerHTML = `
                    <span class="var-row-marker">${isUpdated ? '⬅️' : '●'}</span>
                    <span class="var-row-value">${k} = ${fmt(val)}</span>
                `;
                varsContainer.appendChild(item);
            });
        }

        // 4. شاشة الطباعة
        if (state.printedLines.length === 0) {
            screenBox.innerHTML = `<span style="color: #64748b; font-size: 12.5px;">بانتظار أمر (اطبع)...</span>`;
        } else {
            screenBox.innerHTML = '';
            state.printedLines.forEach(line => {
                const div = document.createElement('div');
                div.className = 'screen-output-line';
                div.innerHTML = `<span>🖥️</span><span>${line}</span>`;
                screenBox.appendChild(div);
            });
        }
    }

    // تحريك النقطة المضيئة على طول مسار السهم SVG
    function animateDotOnConnection(connId, durationMs) {
        if (window.__FAST_TEST_RUN) {
            return Promise.resolve();
        }
        return new Promise((resolve) => {
            const group = document.querySelector(`g.connection-group[data-conn-id="${connId}"]`);
            const dot = document.getElementById('flowRunnerDot');
            if (!group || !dot) {
                resolve();
                return;
            }
            const path = group.querySelector('path.arrow-line');
            if (!path || typeof path.getTotalLength !== 'function') {
                resolve();
                return;
            }

            group.classList.add('active-flow');
            const totalLen = path.getTotalLength();
            dot.style.display = 'block';

            const startTime = performance.now();
            const animDuration = Math.min(Math.max(durationMs * 0.55, 220), 650);

            function frame(now) {
                if (state.status === 'idle') {
                    dot.style.display = 'none';
                    group.classList.remove('active-flow');
                    resolve();
                    return;
                }
                const t = Math.min(1, (now - startTime) / animDuration);
                const pt = path.getPointAtLength(t * totalLen);
                dot.setAttribute('cx', pt.x);
                dot.setAttribute('cy', pt.y);

                if (t < 1) {
                    requestAnimationFrame(frame);
                } else {
                    setTimeout(() => {
                        dot.style.display = 'none';
                        group.classList.remove('active-flow');
                        resolve();
                    }, 80);
                }
            }

            requestAnimationFrame(frame);
        });
    }

    // تلوين الشكل الحالي وإظهار شارة الخطوة
    function highlightExecutedNode(nodeId, badgeText, colorIndex) {
        document.querySelectorAll('.flow-node').forEach(el => {
            el.classList.remove('executing');
        });
        const nodeEl = document.querySelector(`.flow-node[data-node-id="${nodeId}"]`);
        if (!nodeEl) return;

        nodeEl.classList.add('executing', 'executed');
        const badge = nodeEl.querySelector('.node-step-badge');
        if (badge && badgeText) {
            badge.textContent = badgeText;
        }
        const shapeBg = nodeEl.querySelector('.node-shape-fill');
        if (shapeBg) {
            const col = STEP_HIGHLIGHT_COLORS[colorIndex % STEP_HIGHLIGHT_COLORS.length];
            shapeBg.style.fill = col;
            shapeBg.style.fillOpacity = '0.88';
        }
    }

    // طلب إدخال رقم من الطالب أثناء التشغيل إذا كان المتغير في وضع prompt
    function askStudentForInput(varName) {
        return new Promise((resolve) => {
            const modal = document.getElementById('runtimeInputModal');
            const promptEl = document.getElementById('runtimeInputPrompt');
            const inputEl = document.getElementById('runtimeInputField');
            const btnSubmit = document.getElementById('btnSubmitRuntimeInput');

            promptEl.textContent = `أدخل قيمة المتغير (${varName}):`;
            inputEl.value = state.variables[varName] ?? 2;
            modal.classList.add('open');
            setTimeout(() => {
                inputEl.focus();
                inputEl.select();
            }, 60);

            function finish() {
                const val = parseFloat(inputEl.value);
                modal.classList.remove('open');
                btnSubmit.removeEventListener('click', finish);
                inputEl.removeEventListener('keydown', onKey);
                resolve(isNaN(val) ? 0 : val);
            }

            function onKey(e) {
                if (e.key === 'Enter') finish();
            }

            btnSubmit.addEventListener('click', finish);
            inputEl.addEventListener('keydown', onKey);
        });
    }

    // تنفيذ خطوة واحدة في المخطط
    async function executeSingleStep() {
        if (state.isAnimatingArrow) return;

        const graph = window.FlowCanvas.exportGraphData();
        const fmt = window.AppSettings.formatNum;
        const maxSteps = window.AppSettings.get().maxLoopSteps || 60;

        // إذا لم نبدأ بعد، نتحقق من المخطط ونقف عند البداية
        if (!state.currentNodeId) {
            const check = validateGraph(graph);
            if (!check.ok) {
                state.status = 'error';
                setStatusBanner('⚠️', check.msg, 'error');
                window.AppSettings.showToast(check.msg, 'error');
                window.AppSettings.playSound('error');
                if (check.nodeId && window.FlowCanvas) {
                    window.FlowCanvas.selectNode(check.nodeId);
                }
                updateControlButtons();
                return false;
            }

            state.currentNodeId = check.startNode.id;
            state.transitionCount = 1;
            highlightExecutedNode(state.currentNodeId, 'بداية', 0);
            setStatusBanner('▶️', 'بدأ تنفيذ المخطط الانسيابي...', 'running');
            window.AppSettings.playSound('step');
            document.getElementById('btnResetExec').disabled = false;
            return true;
        }

        // حماية من الحلقات اللانهائية
        if (state.transitionCount > maxSteps) {
            pauseAutoRun();
            state.status = 'error';
            const msg = `توقف تلقائي: دار المخطط أكثر من (${fmt(maxSteps)}) خطوة! تحقق من شرط الحلقة التكرارية حتى لا يستمر بلا نهاية.`;
            setStatusBanner('🛑', msg, 'error');
            window.AppSettings.showToast(msg, 'error', 5000);
            window.AppSettings.playSound('error');
            updateControlButtons();
            return false;
        }

        const currentNode = graph.nodes.find(n => n.id === state.currentNodeId);
        if (!currentNode) return false;

        // تحديد السهم الخارج من الشكل الحالي
        let chosenConn = null;
        if (currentNode.type === 'decision') {
            const d = currentNode.data || {};
            const leftEval = evaluateOperand(d.leftOperand ?? 'ج');
            if (!leftEval.ok) return failWithError(leftEval.msg, currentNode.id);

            const rightEval = evaluateOperand(d.rightOperand ?? '10');
            if (!rightEval.ok) return failWithError(rightEval.msg, currentNode.id);

            const lv = leftEval.value;
            const rv = rightEval.value;
            const cmp = d.comparator || '>';
            let condResult = false;
            if (cmp === '>') condResult = lv > rv;
            else if (cmp === '<') condResult = lv < rv;
            else if (cmp === '==') condResult = lv === rv;
            else if (cmp === '>=') condResult = lv >= rv;
            else if (cmp === '<=') condResult = lv <= rv;
            else if (cmp === '!=') condResult = lv !== rv;

            const branchPort = condResult ? 'yes' : 'no';
            const branchWord = condResult ? 'نعم ✅' : 'لا ❌';
            setStatusBanner('🔀', `التحقق من الشرط (${ fmt(lv) } ${ d.comparator } ${ fmt(rv) }) ⬅️ النتيجة: ${branchWord}`, 'running');

            chosenConn = graph.connections.find(c => c.from === currentNode.id && c.fromPort === branchPort);
            if (!chosenConn) {
                return failWithError(`فرع (${condResult ? 'نعم' : 'لا'}) في شكل القرار غير موصل بأي سهم!`, currentNode.id);
            }
        } else if (currentNode.type !== 'end') {
            chosenConn = graph.connections.find(c => c.from === currentNode.id);
            if (!chosenConn) {
                return failWithError('هذا الشكل غير موصل بسهم إلى الخطوة التالية!', currentNode.id);
            }
        }

        // تحريك النقطة المضيئة على السهم إلى الشكل التالي
        if (chosenConn) {
            state.isAnimatingArrow = true;
            await animateDotOnConnection(chosenConn.id, getSpeedDelayMs());
            state.isAnimatingArrow = false;
            state.currentNodeId = chosenConn.to;
            state.transitionCount++;
        }

        const targetNode = graph.nodes.find(n => n.id === state.currentNodeId);
        if (!targetNode) return false;

        // تنفيذ الشكل الجديد الذي وصلنا إليه
        if (targetNode.type === 'input') {
            const vars = (targetNode.data && targetNode.data.vars) || [];
            for (const v of vars) {
                let val = Number(v.value) || 0;
                if (v.mode === 'prompt') {
                    const wasRunning = state.status === 'running';
                    if (wasRunning) clearTimeout(state.timerId);
                    val = await askStudentForInput(v.name);
                }
                state.variables[v.name] = val;
                state.lastUpdatedVar = v.name;
            }
            const summary = vars.map(v => `${v.name}=${fmt(state.variables[v.name])}`).join(' ، ');
            highlightExecutedNode(targetNode.id, 'إدخال', state.transitionCount);
            setStatusBanner('📥', `تم إدخال القيم في الذاكرة: ${summary}`, 'running');
            window.AppSettings.playSound('step');
            renderMonitorPanels();
        } else if (targetNode.type === 'process') {
            const d = targetNode.data || {};
            const targetVar = d.targetVar || 'ج';
            const leftEval = evaluateOperand(d.leftOperand ?? 'أ');
            if (!leftEval.ok) return failWithError(leftEval.msg, targetNode.id);

            let resultVal = leftEval.value;
            const op = d.operator || '+';

            if (op !== 'assign') {
                const rightEval = evaluateOperand(d.rightOperand ?? 'ب');
                if (!rightEval.ok) return failWithError(rightEval.msg, targetNode.id);
                const rv = rightEval.value;

                if (op === '+') resultVal = leftEval.value + rv;
                else if (op === '-') resultVal = leftEval.value - rv;
                else if (op === '*') resultVal = leftEval.value * rv;
                else if (op === '/') {
                    if (rv === 0) return failWithError('لا يمكن القسمة على صفر (0) في الرياضيات!', targetNode.id);
                    resultVal = Math.round((leftEval.value / rv) * 100) / 100;
                }
            }

            state.variables[targetVar] = resultVal;
            state.lastUpdatedVar = targetVar;
            state.calcCounter++;

            const exprText = window.FlowEditor.formatProcessExpressionText(targetNode);
            const resText = `${targetVar} = ${fmt(resultVal)}`;

            state.operationsLog.push({
                num: state.calcCounter,
                nodeId: targetNode.id,
                text: exprText
            });

            state.resultsLog.push({
                num: state.calcCounter,
                nodeId: targetNode.id,
                text: resText
            });

            highlightExecutedNode(targetNode.id, `عملية ${fmt(state.calcCounter)}`, state.calcCounter);
            setStatusBanner('🧮', `العملية (${fmt(state.calcCounter)}): [ ${exprText} ] ⬅️ الناتج: ${resText}`, 'running');
            window.AppSettings.playSound('step');
            renderMonitorPanels();
        } else if (targetNode.type === 'decision') {
            highlightExecutedNode(targetNode.id, 'تحقق 🔀', state.transitionCount);
            const d = targetNode.data || {};
            setStatusBanner('🤔', `فحص الشرط: هل (${d.leftOperand} ${d.comparator} ${d.rightOperand}) ؟`, 'running');
            window.AppSettings.playSound('step');
        } else if (targetNode.type === 'output') {
            const d = targetNode.data || {};
            let outStr = '';
            if (d.outputType === 'text') {
                outStr = d.customText || '';
            } else {
                const vn = d.varName || 'ج';
                if (!Object.prototype.hasOwnProperty.call(state.variables, vn)) {
                    return failWithError(`المتغير (${vn}) المراد طباعته ليس له قيمة بعد!`, targetNode.id);
                }
                outStr = `${vn} = ${fmt(state.variables[vn])}`;
            }
            state.printedLines.push(outStr);
            highlightExecutedNode(targetNode.id, 'طباعة 📤', state.transitionCount);
            setStatusBanner('📤', `تمت الطباعة على الشاشة: ${outStr}`, 'running');
            window.AppSettings.playSound('step');
            renderMonitorPanels();
        } else if (targetNode.type === 'connector') {
            highlightExecutedNode(targetNode.id, '●', state.transitionCount);
        } else if (targetNode.type === 'end') {
            highlightExecutedNode(targetNode.id, 'نهاية ✅', 3);
            state.status = 'completed';
            clearTimeout(state.timerId);
            setStatusBanner('🎉', 'اكتمل تنفيذ المخطط الانسيابي بنجاح! أحسنت العمل.', 'completed');
            window.AppSettings.playSound('success');
            window.AppSettings.showToast('اكتمل تنفيذ المخطط بنجاح! راجع العمليات والنواتج على اليسار 🎉', 'success');
            updateControlButtons();
            return false;
        }

        return true;
    }

    function failWithError(msg, nodeId) {
        pauseAutoRun();
        state.status = 'error';
        setStatusBanner('⚠️', msg, 'error');
        window.AppSettings.showToast(msg, 'error', 4500);
        window.AppSettings.playSound('error');
        if (nodeId && window.FlowCanvas) {
            window.FlowCanvas.selectNode(nodeId);
        }
        updateControlButtons();
        return false;
    }

    function scheduleNextAutoStep() {
        clearTimeout(state.timerId);
        if (state.status !== 'running') return;
        state.timerId = setTimeout(async () => {
            if (state.status !== 'running') return;
            const keepGoing = await executeSingleStep();
            if (keepGoing && state.status === 'running') {
                scheduleNextAutoStep();
            }
        }, getSpeedDelayMs());
    }

    async function toggleAutoRun() {
        if (state.status === 'running') {
            pauseAutoRun();
            return;
        }
        if (state.status === 'completed' || state.status === 'error') {
            resetExecution(false);
        }
        state.status = 'running';
        updateControlButtons();
        const keepGoing = await executeSingleStep();
        if (keepGoing && state.status === 'running') {
            scheduleNextAutoStep();
        }
    }

    function pauseAutoRun() {
        clearTimeout(state.timerId);
        if (state.status === 'running') {
            state.status = 'paused';
            setStatusBanner('⏸️', 'تم إيقاف التنفيذ مؤقتاً — اضغط (تشغيل) أو (خطوة) للمتابعة', '');
        }
        updateControlButtons();
    }

    async function stepManual() {
        pauseAutoRun();
        if (state.status === 'completed' || state.status === 'error') {
            resetExecution(false);
        }
        state.status = 'paused';
        updateControlButtons();
        await executeSingleStep();
        updateControlButtons();
    }

    function resetExecution(showMessage = true) {
        clearTimeout(state.timerId);
        state = {
            status: 'idle',
            currentNodeId: null,
            variables: {},
            lastUpdatedVar: null,
            operationsLog: [],
            resultsLog: [],
            printedLines: [],
            calcCounter: 0,
            transitionCount: 0,
            timerId: null,
            isAnimatingArrow: false
        };

        const dot = document.getElementById('flowRunnerDot');
        if (dot) dot.style.display = 'none';

        document.querySelectorAll('.flow-node').forEach(el => {
            el.classList.remove('executing', 'executed');
            const fillEl = el.querySelector('.node-shape-fill');
            if (fillEl) {
                fillEl.style.fill = '';
                fillEl.style.fillOpacity = '';
            }
        });

        document.querySelectorAll('g.connection-group').forEach(g => {
            g.classList.remove('active-flow');
        });

        renderMonitorPanels();
        updateControlButtons();
        if (showMessage) {
            setStatusBanner('✨', 'جاهز للرسم والتنفيذ — اضغط مرتين على أي شكل لتعديله', '');
        }
    }

    function updateControlButtons() {
        const btnRun = document.getElementById('btnRun');
        const btnRunLabel = document.getElementById('btnRunLabel');
        const btnReset = document.getElementById('btnResetExec');

        if (state.status === 'running') {
            btnRunLabel.textContent = 'إيقاف مؤقت';
            btnRun.querySelector('span:first-child').textContent = '⏸️';
        } else {
            btnRunLabel.textContent = 'تشغيل';
            btnRun.querySelector('span:first-child').textContent = '▶️';
        }

        btnReset.disabled = (state.status === 'idle' && state.operationsLog.length === 0);
    }

    // توليد خطوات الخوارزمية النصية تلقائياً (Pseudocode) لربط الرسم بمنهج الكتاب المدرسي
    function updatePseudocodePanel(graph) {
        const listEl = document.getElementById('pseudocodeList');
        if (!listEl) return;
        const fmt = window.AppSettings ? window.AppSettings.formatNum : (x => x);

        const nodes = graph.nodes || [];
        if (nodes.length === 0) {
            listEl.innerHTML = `<div class="empty-placeholder">ارسم مخططاً لتظهر خطوات الحل النصية هنا تلقائياً</div>`;
            return;
        }

        // ترتيب الأشكال من الأعلى للأسفل لعرض الخوارزمية بوضوح
        const sorted = [...nodes].sort((a, b) => a.y - b.y);
        listEl.innerHTML = '';
        let stepNum = 1;

        sorted.forEach(n => {
            if (n.type === 'connector') return;
            const div = document.createElement('div');
            div.className = 'pseudo-step';
            const d = n.data || {};
            let text = '';

            if (n.type === 'start') {
                text = `البداية`;
            } else if (n.type === 'input') {
                const vars = (d.vars || []).map(v => v.mode === 'prompt' ? v.name : `${v.name} = ${fmt(v.value)}`).join(' ، ');
                text = `إدخال القيم: (${vars})`;
            } else if (n.type === 'process') {
                text = `احسب العملية: ${window.FlowEditor.formatProcessExpressionText(n)}`;
            } else if (n.type === 'decision') {
                const cmpInfo = window.FlowEditor.getComparatorInfo(d.comparator || '>');
                text = `تحقق من الشرط: هل (${fmt(d.leftOperand)} ${cmpInfo.label} ${fmt(d.rightOperand)}) ؟ (تفرع نعم / لا)`;
            } else if (n.type === 'output') {
                text = d.outputType === 'text' ? `اطبع العبارة: "${d.customText}"` : `اطبع قيمة المتغير (${d.varName || 'ج'})`;
            } else if (n.type === 'end') {
                text = `النهاية`;
            }

            div.textContent = `${fmt(stepNum)}. ${text}`;
            listEl.appendChild(div);
            stepNum++;
        });
    }

    function initExecutorControls() {
        document.getElementById('btnRun').addEventListener('click', toggleAutoRun);
        document.getElementById('btnStep').addEventListener('click', stepManual);
        document.getElementById('btnResetExec').addEventListener('click', () => resetExecution(true));

        // التبديل بين تبويب (العمليات والنواتج) وتبويب (خطوات الخوارزمية)
        const tabTrace = document.getElementById('tabBtnTrace');
        const tabPseudo = document.getElementById('tabBtnPseudo');
        const bodyTrace = document.getElementById('leftTabTrace');
        const bodyPseudo = document.getElementById('leftTabPseudo');

        tabTrace.addEventListener('click', () => {
            tabTrace.classList.add('active');
            tabPseudo.classList.remove('active');
            bodyTrace.style.display = 'flex';
            bodyPseudo.style.display = 'none';
        });

        tabPseudo.addEventListener('click', () => {
            tabPseudo.classList.add('active');
            tabTrace.classList.remove('active');
            bodyPseudo.style.display = 'flex';
            bodyTrace.style.display = 'none';
            if (window.FlowCanvas) {
                updatePseudocodePanel(window.FlowCanvas.exportGraphData());
            }
        });
    }

    async function runAllFast() {
        window.__FAST_TEST_RUN = true;
        resetExecution(false);
        state.status = 'running';
        let guard = 0;
        while (guard < 40) {
            guard++;
            const keepGoing = await executeSingleStep();
            if (!keepGoing) break;
        }
        window.__FAST_TEST_RUN = false;
    }

    window.FlowExecutor = {
        getState: () => state,
        resetExecution,
        runAllFast,
        updatePseudocodePanel,
        initExecutorControls
    };
})();
