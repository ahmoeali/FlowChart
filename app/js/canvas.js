/**
 * canvas.js
 * محرك الرسم التفاعلي، السحب والإفلات، توصيل الأسهم المغناطيسي،
 * التراجع والإعادة (Undo/Redo)، حفظ وفتح ملفات (.flow)، وتصدير الصور (PNG)
 */

(function () {
    const AUTOSAVE_KEY = 'flowchart_autosave_graph_v1';

    let nodes = [];
    let connections = [];
    let selectedNodeId = null;
    let selectedConnId = null;
    let zoomScale = 1.0;

    // سجل التراجع والإعادة (Undo / Redo)
    let historyStack = [];
    let historyIndex = -1;

    // حالة السحب الحالية (تحريك شكل أو سحب سهم جديد)
    let dragState = null;

    function getNodeSize(type) {
        if (type === 'decision') return { w: 186, h: 110 };
        if (type === 'connector') return { w: 58, h: 58 };
        return { w: 176, h: 86 };
    }

    function getDefaultNodeData(type) {
        switch (type) {
            case 'start':
                return { label: 'بداية' };
            case 'end':
                return { label: 'نهاية' };
            case 'input':
                return {
                    vars: [
                        { name: 'أ', mode: 'fixed', value: 2 },
                        { name: 'ب', mode: 'fixed', value: 3 }
                    ]
                };
            case 'process':
                return {
                    targetVar: 'ج',
                    leftOperand: 'أ',
                    operator: '+',
                    rightOperand: 'ب'
                };
            case 'decision':
                return {
                    leftOperand: 'ج',
                    comparator: '>',
                    rightOperand: '10'
                };
            case 'output':
                return {
                    outputType: 'var',
                    varName: 'ج',
                    customText: ''
                };
            case 'connector':
                return {};
            default:
                return {};
        }
    }

    // حفظ اللقطة الحالية في سجل التراجع والحفظ التلقائي
    function saveHistoryState() {
        const snapshot = JSON.stringify({ nodes, connections });
        if (historyIndex >= 0 && historyStack[historyIndex] === snapshot) {
            return;
        }
        historyStack = historyStack.slice(0, historyIndex + 1);
        historyStack.push(snapshot);
        if (historyStack.length > 50) {
            historyStack.shift();
        }
        historyIndex = historyStack.length - 1;
        updateUndoRedoButtons();

        try {
            localStorage.setItem(AUTOSAVE_KEY, snapshot);
        } catch (e) {}

        if (window.FlowExecutor) {
            window.FlowExecutor.updatePseudocodePanel({ nodes, connections });
        }
    }

    function updateUndoRedoButtons() {
        const btnUndo = document.getElementById('btnUndo');
        const btnRedo = document.getElementById('btnRedo');
        if (btnUndo) btnUndo.disabled = historyIndex <= 0;
        if (btnRedo) btnRedo.disabled = historyIndex >= historyStack.length - 1;
    }

    function undo() {
        if (historyIndex <= 0) return;
        historyIndex--;
        const data = JSON.parse(historyStack[historyIndex]);
        nodes = data.nodes || [];
        connections = data.connections || [];
        selectedNodeId = null;
        selectedConnId = null;
        if (window.FlowExecutor) window.FlowExecutor.resetExecution(false);
        renderAll();
        updateUndoRedoButtons();
    }

    function redo() {
        if (historyIndex >= historyStack.length - 1) return;
        historyIndex++;
        const data = JSON.parse(historyStack[historyIndex]);
        nodes = data.nodes || [];
        connections = data.connections || [];
        selectedNodeId = null;
        selectedConnId = null;
        if (window.FlowExecutor) window.FlowExecutor.resetExecution(false);
        renderAll();
        updateUndoRedoButtons();
    }

    // توليد رسم SVG الخاص بكل نوع شكل هندسي
    function buildNodeShapeSVG(type) {
        if (type === 'start') {
            return `
                <svg class="node-shape-svg" viewBox="0 0 176 86">
                    <ellipse class="node-shape-fill" cx="88" cy="43" rx="83" ry="38"
                        fill="var(--color-start)" fill-opacity="0.16"
                        stroke="var(--color-start)" stroke-width="var(--shape-stroke-width)" />
                </svg>
            `;
        }
        if (type === 'end') {
            return `
                <svg class="node-shape-svg" viewBox="0 0 176 86">
                    <ellipse class="node-shape-fill" cx="88" cy="43" rx="83" ry="38"
                        fill="var(--color-end)" fill-opacity="0.16"
                        stroke="var(--color-end)" stroke-width="var(--shape-stroke-width)" />
                </svg>
            `;
        }
        if (type === 'input') {
            return `
                <svg class="node-shape-svg" viewBox="0 0 176 86">
                    <polygon class="node-shape-fill" points="28,5 171,5 148,81 5,81"
                        fill="var(--color-input)" fill-opacity="0.16"
                        stroke="var(--color-input)" stroke-width="var(--shape-stroke-width)" stroke-linejoin="round" />
                </svg>
            `;
        }
        if (type === 'output') {
            return `
                <svg class="node-shape-svg" viewBox="0 0 176 86">
                    <polygon class="node-shape-fill" points="28,5 171,5 148,81 5,81"
                        fill="var(--color-output)" fill-opacity="0.16"
                        stroke="var(--color-output)" stroke-width="var(--shape-stroke-width)" stroke-linejoin="round" />
                </svg>
            `;
        }
        if (type === 'process') {
            return `
                <svg class="node-shape-svg" viewBox="0 0 176 86">
                    <rect class="node-shape-fill" x="5" y="5" width="166" height="76" rx="8"
                        fill="var(--color-process)" fill-opacity="0.15"
                        stroke="var(--color-process)" stroke-width="var(--shape-stroke-width)" />
                </svg>
            `;
        }
        if (type === 'decision') {
            return `
                <svg class="node-shape-svg" viewBox="0 0 186 110">
                    <polygon class="node-shape-fill" points="93,5 181,55 93,105 5,55"
                        fill="var(--color-decision)" fill-opacity="0.18"
                        stroke="var(--color-decision)" stroke-width="var(--shape-stroke-width)" stroke-linejoin="round" />
                </svg>
            `;
        }
        if (type === 'connector') {
            return `
                <svg class="node-shape-svg" viewBox="0 0 58 58">
                    <circle class="node-shape-fill" cx="29" cy="29" r="24"
                        fill="var(--color-connector)" fill-opacity="0.18"
                        stroke="var(--color-connector)" stroke-width="var(--shape-stroke-width)" />
                </svg>
            `;
        }
        return '';
    }

    // حساب إحداثيات نقاط التوصيل (Ports) لأي شكل
    function getPortCoordinates(node, portType) {
        const size = getNodeSize(node.type);
        const cx = node.x + size.w / 2;
        const cy = node.y + size.h / 2;

        if (portType === 'in') {
            return { x: cx, y: node.y + 4 };
        }
        if (portType === 'in-left') {
            return { x: node.x + 5, y: cy };
        }
        if (portType === 'in-right') {
            return { x: node.x + size.w - 5, y: cy };
        }
        if (portType === 'no') {
            // مخرج "لا" على يسار المعين (كما في صورة المعلم الثانية)
            return { x: node.x + 5, y: cy };
        }
        // مخرج عادي أو مخرج "نعم" في الأسفل
        return { x: cx, y: node.y + size.h - 4 };
    }

    /**
     * توليد مسار السهم الذكي (Orthogonal / Smooth Path)
     * يدعم الأسهم المتسلسلة للأسفل، وتفرع (لا) الجانبي، والالتفاف للأعلى في الحلقات التكرارية
     * مطابق تماماً لتصميم المعلم في الصورتين المرفقتين!
     */
    function computeConnectionPath(fromNode, fromPort, toNode) {
        const startPt = getPortCoordinates(fromNode, fromPort);
        const fromSize = getNodeSize(fromNode.type);
        const toSize = getNodeSize(toNode.type);

        const fromCenterY = fromNode.y + fromSize.h / 2;
        const toCenterY = toNode.y + toSize.h / 2;
        const toTopPt = getPortCoordinates(toNode, 'in');

        // الحالة 1: فرع (لا) الخارج من يسار شكل القرار (المعين)
        if (fromPort === 'no') {
            // إذا كان الشكل الهدف على اليسار وفي نفس المستوى تقريباً (مثل أ = أ × 2 في صورة المعلم الثانية)
            const toRightEdge = { x: toNode.x + toSize.w - 4, y: toCenterY };
            if (toNode.x + toSize.w <= fromNode.x + 20 && Math.abs(toCenterY - fromCenterY) < 65) {
                return {
                    d: `M ${startPt.x} ${startPt.y} L ${toRightEdge.x} ${startPt.y}`,
                    labelPos: { x: (startPt.x + toRightEdge.x) / 2, y: startPt.y - 10 },
                    midPos: { x: (startPt.x + toRightEdge.x) / 2, y: startPt.y }
                };
            }
            // إذا كان الشكل الهدف أسفل وعلى اليسار
            return {
                d: `M ${startPt.x} ${startPt.y} L ${toTopPt.x} ${startPt.y} L ${toTopPt.x} ${toTopPt.y}`,
                labelPos: { x: startPt.x - 22, y: startPt.y - 10 },
                midPos: { x: toTopPt.x, y: (startPt.y + toTopPt.y) / 2 }
            };
        }

        // الحالة 2: سهم حلقة تكرارية صاعد للأعلى (Loop Back Up)
        // مثل السهم الخارج من (أ = أ × 2) والعائد إلى (ج = أ + ب) في صورة المعلم الثانية!
        if (toNode.y <= fromNode.y) {
            const fromTopX = fromNode.x + fromSize.w / 2;
            const fromTopY = fromNode.y + 4;

            // إذا كان الشكل الصاعد على يسار الشكل الهدف (حالة صورة المعلم الثانية)
            if (fromNode.x + fromSize.w < toNode.x + 30) {
                const targetLeftX = toNode.x + 4;
                const targetMidY = toCenterY;
                return {
                    d: `M ${fromTopX} ${fromTopY} L ${fromTopX} ${targetMidY} L ${targetLeftX} ${targetMidY}`,
                    labelPos: null,
                    midPos: { x: fromTopX, y: (fromTopY + targetMidY) / 2 }
                };
            }

            // إذا كانا على نفس الخط العمودي، يلتف السهم من جهة اليسار بأناقة
            const loopLeftX = Math.min(fromNode.x, toNode.x) - 55;
            const targetLeftX = toNode.x + 4;
            return {
                d: `M ${startPt.x} ${startPt.y} L ${startPt.x} ${startPt.y + 22} L ${loopLeftX} ${startPt.y + 22} L ${loopLeftX} ${toCenterY} L ${targetLeftX} ${toCenterY}`,
                labelPos: null,
                midPos: { x: loopLeftX, y: (startPt.y + toCenterY) / 2 }
            };
        }

        // الحالة 3: سهم عادي نازل للأسفل
        if (Math.abs(startPt.x - toTopPt.x) < 8) {
            return {
                d: `M ${startPt.x} ${startPt.y} L ${toTopPt.x} ${toTopPt.y}`,
                labelPos: fromPort === 'yes' ? { x: startPt.x - 22, y: startPt.y + 18 } : null,
                midPos: { x: startPt.x, y: (startPt.y + toTopPt.y) / 2 }
            };
        }

        const midY = (startPt.y + toTopPt.y) / 2;
        return {
            d: `M ${startPt.x} ${startPt.y} L ${startPt.x} ${midY} L ${toTopPt.x} ${midY} L ${toTopPt.x} ${toTopPt.y}`,
            labelPos: fromPort === 'yes' ? { x: startPt.x - 22, y: startPt.y + 18 } : null,
            midPos: { x: (startPt.x + toTopPt.x) / 2, y: midY }
        };
    }

    // رسم جميع الأسهم في طبقة SVG
    function renderConnections() {
        const groupEl = document.getElementById('connectionsGroup');
        if (!groupEl) return;
        groupEl.innerHTML = '';

        connections.forEach(conn => {
            const fromNode = nodes.find(n => n.id === conn.from);
            const toNode = nodes.find(n => n.id === conn.to);
            if (!fromNode || !toNode) return;

            const pathInfo = computeConnectionPath(fromNode, conn.fromPort || 'out', toNode);
            const isSelected = conn.id === selectedConnId;

            const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
            g.setAttribute('class', `connection-group ${isSelected ? 'selected' : ''}`);
            g.setAttribute('data-conn-id', conn.id);

            // مسار شفاف عريض لتسهيل النقر بالماوس للأطفال
            const hitPath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            hitPath.setAttribute('class', 'arrow-hit-area');
            hitPath.setAttribute('d', pathInfo.d);

            // مسار السهم المرئي
            const linePath = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            linePath.setAttribute('class', 'arrow-line');
            linePath.setAttribute('d', pathInfo.d);
            linePath.setAttribute('marker-end', isSelected ? 'url(#arrowhead-selected)' : 'url(#arrowhead-default)');

            g.appendChild(hitPath);
            g.appendChild(linePath);

            // زر حذف السهم في منتصفه عند التحديد أو تمرير الماوس
            if (pathInfo.midPos) {
                const delGroup = document.createElementNS('http://www.w3.org/2000/svg', 'g');
                delGroup.setAttribute('class', 'arrow-delete-btn');
                delGroup.setAttribute('transform', `translate(${pathInfo.midPos.x}, ${pathInfo.midPos.y})`);

                const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
                circle.setAttribute('r', '11');
                circle.setAttribute('fill', '#ef4444');
                circle.setAttribute('stroke', '#ffffff');
                circle.setAttribute('stroke-width', '2');

                const cross = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                cross.setAttribute('x', '0');
                cross.setAttribute('y', '4');
                cross.setAttribute('text-anchor', 'middle');
                cross.setAttribute('fill', '#ffffff');
                cross.setAttribute('font-size', '12');
                cross.setAttribute('font-weight', 'bold');
                cross.textContent = '✕';

                delGroup.appendChild(circle);
                delGroup.appendChild(cross);

                delGroup.addEventListener('click', (e) => {
                    e.stopPropagation();
                    deleteConnection(conn.id);
                });

                g.appendChild(delGroup);
            }

            g.addEventListener('click', (e) => {
                e.stopPropagation();
                selectedConnId = conn.id;
                selectedNodeId = null;
                renderAll();
            });

            groupEl.appendChild(g);
        });
    }

    // رسم جميع الأشكال الهندسية على اللوحة
    function renderNodes() {
        const layer = document.getElementById('nodesLayer');
        if (!layer) return;
        layer.innerHTML = '';

        nodes.forEach(node => {
            const el = document.createElement('div');
            el.className = `flow-node node-${node.type} ${node.id === selectedNodeId ? 'selected' : ''}`;
            el.setAttribute('data-node-id', node.id);
            el.style.left = `${node.x}px`;
            el.style.top = `${node.y}px`;

            // شريط الأدوات السريع فوق الشكل المحدد
            const quickBar = document.createElement('div');
            quickBar.className = 'node-quick-actions';

            if (node.type !== 'connector') {
                const editBtn = document.createElement('button');
                editBtn.className = 'quick-act-btn';
                editBtn.textContent = '✏️ تعديل';
                editBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    window.FlowEditor.openNodeEditor(node);
                });
                quickBar.appendChild(editBtn);
            }

            if (node.type === 'process' || node.type === 'decision') {
                const cycleBtn = document.createElement('button');
                cycleBtn.className = 'quick-act-btn';
                cycleBtn.textContent = '🔄 تغيير العملية';
                cycleBtn.title = 'تغيير العملية الحسابية أو الشرط بضغطة واحدة';
                cycleBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    window.FlowEditor.cycleNodeOperator(node);
                    saveHistoryState();
                    renderAll();
                    window.AppSettings.playSound('pop');
                });
                quickBar.appendChild(cycleBtn);
            }

            const delBtn = document.createElement('button');
            delBtn.className = 'quick-act-btn danger';
            delBtn.textContent = '🗑️ حذف';
            delBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                deleteNode(node.id);
            });
            quickBar.appendChild(delBtn);

            el.appendChild(quickBar);

            // شارة خطوة التنفيذ
            const stepBadge = document.createElement('span');
            stepBadge.className = 'node-step-badge';
            el.appendChild(stepBadge);

            // خلفية الشكل SVG
            el.insertAdjacentHTML('beforeend', buildNodeShapeSVG(node.type));

            // النص داخل الشكل
            const contentDiv = document.createElement('div');
            contentDiv.className = 'node-content';
            contentDiv.innerHTML = window.FlowEditor.formatNodeDisplayHTML(node);
            el.appendChild(contentDiv);

            // نقاط توصيل الأسهم (Ports)
            if (node.type !== 'start') {
                const portIn = document.createElement('div');
                portIn.className = 'node-port port-in';
                portIn.title = 'نقطة دخول السهم';
                portIn.setAttribute('data-port', 'in');
                el.appendChild(portIn);
            }

            if (node.type === 'decision') {
                // مخرج نعم (أسفل) ومخرج لا (يسار)
                const portYes = document.createElement('div');
                portYes.className = 'node-port port-out-yes';
                portYes.title = 'اسحب من هنا لتوصيل مسار (نعم)';
                portYes.setAttribute('data-port', 'yes');
                el.appendChild(portYes);

                const lblYes = document.createElement('span');
                lblYes.className = 'port-badge-label port-badge-yes';
                lblYes.textContent = 'نعم';
                el.appendChild(lblYes);

                const portNo = document.createElement('div');
                portNo.className = 'node-port port-out-no';
                portNo.title = 'اسحب من هنا لتوصيل مسار (لا)';
                portNo.setAttribute('data-port', 'no');
                el.appendChild(portNo);

                const lblNo = document.createElement('span');
                lblNo.className = 'port-badge-label port-badge-no';
                lblNo.textContent = 'لا';
                el.appendChild(lblNo);
            } else if (node.type !== 'end') {
                const portOut = document.createElement('div');
                portOut.className = 'node-port port-out-bottom';
                portOut.title = 'اسحب من هنا لتوصيل سهم إلى الشكل التالي';
                portOut.setAttribute('data-port', 'out');
                el.appendChild(portOut);
            }

            // أحداث الماوس على الشكل (التحديد، التحريك، النقر المزدوج للتعديل، سحب الأسهم)
            el.addEventListener('mousedown', (e) => onNodeMouseDown(e, node));
            el.addEventListener('dblclick', (e) => {
                e.stopPropagation();
                window.FlowEditor.openNodeEditor(node);
            });

            layer.appendChild(el);
        });
    }

    function renderAll() {
        renderNodes();
        renderConnections();
    }

    // التعامل مع الضغط بالماوس على الشكل أو نقطة التوصيل
    function onNodeMouseDown(e, node) {
        if (e.target.closest('.node-quick-actions')) return;
        e.stopPropagation();

        const portEl = e.target.closest('.node-port');
        if (portEl) {
            const portType = portEl.getAttribute('data-port');
            if (portType === 'out' || portType === 'yes' || portType === 'no') {
                startArrowDrag(e, node, portType);
                return;
            }
        }

        selectedNodeId = node.id;
        selectedConnId = null;
        renderAll();

        const stagePos = clientToStageCoords(e.clientX, e.clientY);
        dragState = {
            mode: 'move_node',
            nodeId: node.id,
            offsetX: stagePos.x - node.x,
            offsetY: stagePos.y - node.y,
            moved: false
        };
    }

    // بدء سحب سهم جديد من نقطة خروج
    function startArrowDrag(e, fromNode, fromPort) {
        const startPt = getPortCoordinates(fromNode, fromPort);
        const tempArrow = document.getElementById('tempDragArrow');
        tempArrow.style.display = 'block';
        tempArrow.setAttribute('d', `M ${startPt.x} ${startPt.y} L ${startPt.x} ${startPt.y}`);

        dragState = {
            mode: 'draw_arrow',
            fromNodeId: fromNode.id,
            fromPort: fromPort,
            startX: startPt.x,
            startY: startPt.y,
            hoverTargetNodeId: null
        };
    }

    function clientToStageCoords(clientX, clientY) {
        const stage = document.getElementById('canvasStage');
        const rect = stage.getBoundingClientRect();
        return {
            x: (clientX - rect.left) / zoomScale,
            y: (clientY - rect.top) / zoomScale
        };
    }

    function onGlobalMouseMove(e) {
        if (!dragState) return;
        const pos = clientToStageCoords(e.clientX, e.clientY);

        if (dragState.mode === 'move_node') {
            const node = nodes.find(n => n.id === dragState.nodeId);
            if (!node) return;
            let nx = Math.max(10, pos.x - dragState.offsetX);
            let ny = Math.max(10, pos.y - dragState.offsetY);

            // محاذاة للشبكة (Snap to Grid) إذا كانت مفعلة
            if (window.AppSettings.get().gridMode === 'both') {
                nx = Math.round(nx / 12) * 12;
                ny = Math.round(ny / 12) * 12;
            }

            node.x = nx;
            node.y = ny;
            dragState.moved = true;

            const nodeEl = document.querySelector(`.flow-node[data-node-id="${node.id}"]`);
            if (nodeEl) {
                nodeEl.style.left = `${nx}px`;
                nodeEl.style.top = `${ny}px`;
            }
            renderConnections();
        } else if (dragState.mode === 'draw_arrow') {
            const tempArrow = document.getElementById('tempDragArrow');
            // البحث عن أقرب شكل هدف مغناطيسي
            let targetNode = null;
            for (const n of nodes) {
                if (n.id === dragState.fromNodeId || n.type === 'start') continue;
                const sz = getNodeSize(n.type);
                if (
                    pos.x >= n.x - 22 &&
                    pos.x <= n.x + sz.w + 22 &&
                    pos.y >= n.y - 24 &&
                    pos.y <= n.y + sz.h + 18
                ) {
                    targetNode = n;
                    break;
                }
            }

            document.querySelectorAll('.node-port.port-in').forEach(p => p.classList.remove('magnetic-target'));
            if (targetNode) {
                dragState.hoverTargetNodeId = targetNode.id;
                const targetEl = document.querySelector(`.flow-node[data-node-id="${targetNode.id}"] .port-in`);
                if (targetEl) targetEl.classList.add('magnetic-target');
                const snapPt = getPortCoordinates(targetNode, 'in');
                tempArrow.setAttribute('d', `M ${dragState.startX} ${dragState.startY} L ${snapPt.x} ${snapPt.y}`);
            } else {
                dragState.hoverTargetNodeId = null;
                tempArrow.setAttribute('d', `M ${dragState.startX} ${dragState.startY} L ${pos.x} ${pos.y}`);
            }
        }
    }

    function onGlobalMouseUp() {
        if (!dragState) return;

        if (dragState.mode === 'move_node') {
            if (dragState.moved) {
                saveHistoryState();
            }
        } else if (dragState.mode === 'draw_arrow') {
            const tempArrow = document.getElementById('tempDragArrow');
            tempArrow.style.display = 'none';
            document.querySelectorAll('.node-port.port-in').forEach(p => p.classList.remove('magnetic-target'));

            if (dragState.hoverTargetNodeId) {
                addConnection(dragState.fromNodeId, dragState.fromPort, dragState.hoverTargetNodeId);
            }
        }

        dragState = null;
    }

    // إضافة سهم جديد بين شكلين
    function addConnection(fromId, fromPort, toId) {
        if (fromId === toId) return;
        // استبدال أي سهم سابق يخرج من نفس المنفذ (لكل منفذ سهم واحد)
        connections = connections.filter(c => !(c.from === fromId && c.fromPort === fromPort));
        connections.push({
            id: 'conn_' + Date.now() + '_' + Math.floor(Math.random() * 1000),
            from: fromId,
            fromPort: fromPort || 'out',
            to: toId
        });
        saveHistoryState();
        renderAll();
        window.AppSettings.playSound('pop');
    }

    // إضافة شكل جديد إلى اللوحة (مع توصيل تلقائي ذكي إذا كان قريباً أو مضافاً بالضغط)
    function addNewShape(type, x, y, autoConnectFromNode = null) {
        if (type === 'start' && nodes.some(n => n.type === 'start')) {
            const existingStart = nodes.find(n => n.type === 'start');
            selectedNodeId = existingStart.id;
            renderAll();
            window.AppSettings.showToast('يوجد شكل (بداية) بالفعل في المخطط! تم تحديده لك.', 'info');
            return;
        }

        const newNode = {
            id: 'node_' + Date.now() + '_' + Math.floor(Math.random() * 1000),
            type: type,
            x: Math.max(20, Math.round(x / 12) * 12),
            y: Math.max(20, Math.round(y / 12) * 12),
            data: getDefaultNodeData(type)
        };

        nodes.push(newNode);

        // التوصيل التلقائي إذا طلب أو إذا أفلت الشكل أسفل شكل غير موصل مباشرة
        if (autoConnectFromNode && autoConnectFromNode.type !== 'end' && type !== 'start') {
            const port = autoConnectFromNode.type === 'decision' ? 'yes' : 'out';
            const hasExisting = connections.some(c => c.from === autoConnectFromNode.id && c.fromPort === port);
            if (!hasExisting) {
                connections.push({
                    id: 'conn_' + Date.now(),
                    from: autoConnectFromNode.id,
                    fromPort: port,
                    to: newNode.id
                });
            }
        } else if (type !== 'start') {
            // فحص ما إذا كان الشكل الجديد قد أُفلت تحت شكل آخر قريب غير موصل
            const candidate = nodes.find(n =>
                n.id !== newNode.id &&
                n.type !== 'end' &&
                Math.abs(n.x - newNode.x) < 90 &&
                newNode.y > n.y &&
                newNode.y - n.y < 190 &&
                !connections.some(c => c.from === n.id && (c.fromPort === 'out' || c.fromPort === 'yes'))
            );
            if (candidate) {
                const port = candidate.type === 'decision' ? 'yes' : 'out';
                connections.push({
                    id: 'conn_' + Date.now(),
                    from: candidate.id,
                    fromPort: port,
                    to: newNode.id
                });
            }
        }

        selectedNodeId = newNode.id;
        selectedConnId = null;
        saveHistoryState();
        renderAll();
        window.AppSettings.playSound('pop');
    }

    function deleteNode(nodeId) {
        nodes = nodes.filter(n => n.id !== nodeId);
        connections = connections.filter(c => c.from !== nodeId && c.to !== nodeId);
        if (selectedNodeId === nodeId) selectedNodeId = null;
        if (window.FlowExecutor) window.FlowExecutor.resetExecution(false);
        saveHistoryState();
        renderAll();
    }

    function deleteConnection(connId) {
        connections = connections.filter(c => c.id !== connId);
        if (selectedConnId === connId) selectedConnId = null;
        if (window.FlowExecutor) window.FlowExecutor.resetExecution(false);
        saveHistoryState();
        renderAll();
    }

    // حفظ المشروع بصيغة (.flow) ليعود الطالب إليه في حصة أخرى
    function saveProjectFile() {
        const student = window.AppSettings.getStudentInfo();
        const payload = {
            app: 'FlowChart_School_v1',
            savedAt: new Date().toISOString(),
            studentInfo: student,
            graph: { nodes, connections }
        };
        const jsonStr = JSON.stringify(payload, null, 2);
        const safeName = (student.name ? `${student.name}_` : '') + (student.projectTitle || 'مخطط_انسيابي');
        const fileName = safeName.replace(/[\\/:*?"<>|\s]+/g, '_') + '.flow';

        const blob = new Blob([jsonStr], { type: 'application/json;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = fileName;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);

        window.AppSettings.showToast(`تم حفظ ملف المشروع (${fileName}) بنجاح 💾`, 'success');
    }

    // فتح ملف مشروع (.flow)
    function openProjectFile(file) {
        if (!file) return;
        const reader = new FileReader();
        reader.onload = (e) => {
            try {
                const parsed = JSON.parse(e.target.result);
                const graphData = parsed.graph || parsed;
                if (!graphData.nodes || !Array.isArray(graphData.nodes)) {
                    throw new Error('Invalid file');
                }
                if (parsed.studentInfo) {
                    window.AppSettings.setStudentInfo(parsed.studentInfo);
                }
                loadGraphData(graphData, true);
                window.AppSettings.showToast('تم فتح المشروع بنجاح! يمكنك متابعة العمل عليه الآن 📂', 'success');
            } catch (err) {
                window.AppSettings.showToast('عذراً، هذا الملف غير صالح كملف مخطط انسيابي (.flow)', 'error');
            }
        };
        reader.readAsText(file);
    }

    // تصدير المخطط والنتائج كصورة PNG عالية الدقة جاهزة للطباعة أو التسليم للمعلم
    function exportFlowchartAsPng() {
        if (nodes.length === 0) {
            window.AppSettings.showToast('المخطط فارغ! ارسم بعض الأشكال أولاً قبل حفظ الصورة.', 'error');
            return;
        }

        const settings = window.AppSettings.get();
        const student = window.AppSettings.getStudentInfo();
        const execState = window.FlowExecutor.getState();
        const fmt = window.AppSettings.formatNum;

        const outCanvas = document.createElement('canvas');
        outCanvas.width = 1280;
        outCanvas.height = 860;
        const ctx = outCanvas.getContext('2d');

        // خلفية الصورة
        ctx.fillStyle = '#f8fafc';
        ctx.fillRect(0, 0, outCanvas.width, outCanvas.height);

        // ترويسة الورقة (اسم المدرسة، اسم الطالب، الصف، عنوان الواجب)
        ctx.fillStyle = '#1e3a8a';
        ctx.fillRect(0, 0, outCanvas.width, 76);

        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 22px Tahoma, Arial, sans-serif';
        ctx.textAlign = 'right';
        ctx.fillText(`💠 ${settings.schoolName}`, outCanvas.width - 28, 34);

        ctx.font = 'bold 16px Tahoma, Arial, sans-serif';
        const stText = `الطالب: ${student.name || 'غير محدد'}   |   الصف: ${student.className || 'غير محدد'}   |   العنوان: ${student.projectTitle || 'مخطط انسيابي'}`;
        ctx.fillText(stText, outCanvas.width - 28, 62);

        // رسم إطار المخطط (يمين ووسط) وإطار العمليات والنواتج (يسار)
        ctx.strokeStyle = '#cbd5e1';
        ctx.lineWidth = 2;
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(360, 92, 900, 745);
        ctx.strokeRect(360, 92, 900, 745);

        ctx.fillRect(20, 92, 324, 745);
        ctx.strokeRect(20, 92, 324, 745);

        // رسم سجل العمليات والنواتج والقيم الحالية على يسار الصورة
        ctx.fillStyle = '#1e293b';
        ctx.font = 'bold 18px Tahoma, Arial, sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('العمليات المنفذة', 182, 125);

        ctx.textAlign = 'right';
        ctx.font = 'bold 15px Tahoma, Arial, sans-serif';
        let yCursor = 155;
        execState.operationsLog.slice(0, 7).forEach(op => {
            ctx.fillText(`${fmt(op.num)} |   ${op.text}`, 315, yCursor);
            yCursor += 26;
        });

        ctx.textAlign = 'center';
        ctx.font = 'bold 18px Tahoma, Arial, sans-serif';
        ctx.fillText('النواتج', 182, 365);

        ctx.textAlign = 'right';
        ctx.font = 'bold 15px Tahoma, Arial, sans-serif';
        yCursor = 395;
        execState.resultsLog.slice(0, 7).forEach(res => {
            ctx.fillText(`${fmt(res.num)} |   ${res.text}`, 315, yCursor);
            yCursor += 26;
        });

        ctx.textAlign = 'center';
        ctx.font = 'bold 18px Tahoma, Arial, sans-serif';
        ctx.fillText('القيم النهائية والمخرجات', 182, 605);

        ctx.textAlign = 'right';
        ctx.font = 'bold 15px Tahoma, Arial, sans-serif';
        yCursor = 635;
        Object.keys(execState.variables).forEach(k => {
            ctx.fillText(`${k} = ${fmt(execState.variables[k])}`, 315, yCursor);
            yCursor += 26;
        });

        // حساب إزاحة الرسم ليتوسط مساحة الـ 900x745
        const minX = Math.min(...nodes.map(n => n.x));
        const maxX = Math.max(...nodes.map(n => n.x + getNodeSize(n.type).w));
        const minY = Math.min(...nodes.map(n => n.y));
        const offsetX = 360 + (900 - (maxX - minX)) / 2 - minX;
        const offsetY = 115 - minY;

        // رسم الأسهم
        ctx.strokeStyle = '#475569';
        ctx.lineWidth = 3;
        connections.forEach(conn => {
            const fn = nodes.find(n => n.id === conn.from);
            const tn = nodes.find(n => n.id === conn.to);
            if (!fn || !tn) return;
            const p1 = getPortCoordinates(fn, conn.fromPort || 'out');
            const p2 = getPortCoordinates(tn, 'in');
            ctx.beginPath();
            ctx.moveTo(p1.x + offsetX, p1.y + offsetY);
            ctx.lineTo(p2.x + offsetX, p2.y + offsetY);
            ctx.stroke();
        });

        // رسم الأشكال والنصوص
        nodes.forEach(n => {
            const sz = getNodeSize(n.type);
            const nx = n.x + offsetX;
            const ny = n.y + offsetY;
            const col = settings.colors[n.type] || '#2563eb';

            ctx.fillStyle = '#ffffff';
            ctx.strokeStyle = col;
            ctx.lineWidth = 3;

            ctx.beginPath();
            if (n.type === 'start' || n.type === 'end') {
                ctx.ellipse(nx + sz.w / 2, ny + sz.h / 2, sz.w / 2 - 4, sz.h / 2 - 4, 0, 0, Math.PI * 2);
            } else if (n.type === 'decision') {
                ctx.moveTo(nx + sz.w / 2, ny + 4);
                ctx.lineTo(nx + sz.w - 4, ny + sz.h / 2);
                ctx.lineTo(nx + sz.w / 2, ny + sz.h - 4);
                ctx.lineTo(nx + 4, ny + sz.h / 2);
                ctx.closePath();
            } else if (n.type === 'input' || n.type === 'output') {
                ctx.moveTo(nx + 24, ny + 4);
                ctx.lineTo(nx + sz.w - 4, ny + 4);
                ctx.lineTo(nx + sz.w - 24, ny + sz.h - 4);
                ctx.lineTo(nx + 4, ny + sz.h - 4);
                ctx.closePath();
            } else {
                ctx.rect(nx + 4, ny + 4, sz.w - 8, sz.h - 8);
            }
            ctx.fill();
            ctx.stroke();

            // النص داخل الشكل
            ctx.fillStyle = '#0f172a';
            ctx.font = 'bold 16px Tahoma, Arial, sans-serif';
            ctx.textAlign = 'center';
            const tmpDiv = document.createElement('div');
            tmpDiv.innerHTML = window.FlowEditor.formatNodeDisplayHTML(n).replace(/<br\s*\/?>/gi, '\n');
            const lines = tmpDiv.textContent.split('\n');
            const startTextY = ny + sz.h / 2 - ((lines.length - 1) * 10) + 5;
            lines.forEach((ln, i) => {
                ctx.fillText(ln, nx + sz.w / 2, startTextY + i * 20);
            });
        });

        const dataUrl = outCanvas.toDataURL('image/png');
        const a = document.createElement('a');
        a.href = dataUrl;
        a.download = `${(student.projectTitle || 'مخطط_انسيابي').replace(/\s+/g, '_')}.png`;
        document.body.appendChild(a);
        a.click();
        a.remove();

        window.AppSettings.showToast('تم حفظ صورة المخطط والنتائج بنجاح 🖼️', 'success');
    }

    function loadGraphData(graphData, resetExec = true) {
        nodes = JSON.parse(JSON.stringify(graphData.nodes || []));
        connections = JSON.parse(JSON.stringify(graphData.connections || []));
        selectedNodeId = null;
        selectedConnId = null;
        if (resetExec && window.FlowExecutor) {
            window.FlowExecutor.resetExecution(false);
        }
        saveHistoryState();
        renderAll();
    }

    function exportGraphData() {
        return JSON.parse(JSON.stringify({ nodes, connections }));
    }

    function selectNode(nodeId) {
        selectedNodeId = nodeId;
        selectedConnId = null;
        renderAll();
    }

    function setZoom(newScale) {
        zoomScale = Math.min(1.5, Math.max(0.6, Math.round(newScale * 10) / 10));
        const stage = document.getElementById('canvasStage');
        const txt = document.getElementById('zoomLevelText');
        if (stage) stage.style.transform = `scale(${zoomScale})`;
        if (txt) txt.textContent = `${Math.round(zoomScale * 100)}%`;
    }

    function initCanvasInteractions() {
        const viewport = document.getElementById('canvasViewport');
        const paletteItems = document.querySelectorAll('.shape-palette-item');

        // 1. السحب والإفلات أو الضغط المباشر على الأشكال في القائمة اليمنى
        paletteItems.forEach(item => {
            const shapeType = item.getAttribute('data-shape-type');

            item.addEventListener('dragstart', (e) => {
                e.dataTransfer.setData('text/plain', shapeType);
            });

            // عند الضغط المباشر على الشكل في القائمة اليمنى، يضاف تلقائياً أسفل آخر شكل!
            item.addEventListener('click', () => {
                const refNode = nodes.find(n => n.id === selectedNodeId) || nodes[nodes.length - 1];
                let nx = 360;
                let ny = 45;
                if (refNode) {
                    nx = refNode.x;
                    ny = refNode.y + getNodeSize(refNode.type).h + 38;
                }
                addNewShape(shapeType, nx, ny, refNode);
            });
        });

        viewport.addEventListener('dragover', (e) => {
            e.preventDefault();
        });

        viewport.addEventListener('drop', (e) => {
            e.preventDefault();
            const shapeType = e.dataTransfer.getData('text/plain');
            if (!shapeType) return;
            const pos = clientToStageCoords(e.clientX, e.clientY);
            const sz = getNodeSize(shapeType);
            addNewShape(shapeType, pos.x - sz.w / 2, pos.y - sz.h / 2, null);
        });

        // إلغاء التحديد عند النقر في الفراغ
        viewport.addEventListener('mousedown', (e) => {
            if (e.target === viewport || e.target.id === 'canvasStage' || e.target.id === 'nodesLayer') {
                selectedNodeId = null;
                selectedConnId = null;
                renderAll();
            }
        });

        window.addEventListener('mousemove', onGlobalMouseMove);
        window.addEventListener('mouseup', onGlobalMouseUp);

        // اختصارات لوحة المفاتيح (Delete لحذف الشكل/السهم، Ctrl+Z للتراجع، Ctrl+Y للإعادة)
        window.addEventListener('keydown', (e) => {
            if (document.querySelector('.modal-backdrop.open')) return;
            if (e.key === 'Delete' || e.key === 'Backspace') {
                if (selectedNodeId) deleteNode(selectedNodeId);
                else if (selectedConnId) deleteConnection(selectedConnId);
            } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
                e.preventDefault();
                undo();
            } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') {
                e.preventDefault();
                redo();
            }
        });

        // أزرار الشريط العلوي
        document.getElementById('btnUndo').addEventListener('click', undo);
        document.getElementById('btnRedo').addEventListener('click', redo);

        document.getElementById('btnNewProject').addEventListener('click', () => {
            // مشروع جديد يبدأ تلقائياً بشكل البداية لتسهيل المهمة على الطالب
            loadGraphData({
                nodes: [
                    { id: 'n_start', type: 'start', x: 360, y: 45, data: { label: 'بداية' } }
                ],
                connections: []
            }, true);
            window.AppSettings.showToast('تم فتح مشروع جديد ووضع شكل (البداية) لك تلقائياً 🏠', 'info');
        });

        document.getElementById('btnSaveProject').addEventListener('click', saveProjectFile);

        const fileInput = document.getElementById('fileInputOpen');
        document.getElementById('btnOpenProject').addEventListener('click', () => fileInput.click());
        fileInput.addEventListener('change', (e) => {
            if (e.target.files && e.target.files[0]) {
                openProjectFile(e.target.files[0]);
                fileInput.value = '';
            }
        });

        document.getElementById('btnExportPng').addEventListener('click', exportFlowchartAsPng);

        // أزرار التكبير والتصغير
        document.getElementById('btnZoomIn').addEventListener('click', () => setZoom(zoomScale + 0.1));
        document.getElementById('btnZoomOut').addEventListener('click', () => setZoom(zoomScale - 0.1));
        document.getElementById('btnZoomReset').addEventListener('click', () => setZoom(1.0));

        // تحميل آخر مشروع محفوظ تلقائياً أو المثال الأول الافتراضي (جمع عددين كما في صورة المعلم الأولى)
        let loadedInitial = false;
        try {
            const saved = localStorage.getItem(AUTOSAVE_KEY);
            if (saved) {
                const parsed = JSON.parse(saved);
                if (parsed.nodes && parsed.nodes.length > 0) {
                    loadGraphData(parsed, true);
                    loadedInitial = true;
                }
            }
        } catch (e) {}

        if (!loadedInitial && window.FlowExamples) {
            const allEx = window.FlowExamples.getAllExamples();
            if (allEx.length > 0) {
                loadGraphData(allEx[0].graph, true);
            }
        }

        // دعم أوضاع الاختبار الآلي والمعاينة إن وجدت في الرابط
        const params = new URLSearchParams(window.location.search);
        const testMode = params.get('test_mode');
        if (testMode === 'sum_executed' && window.FlowExamples) {
            const sumEx = window.FlowExamples.getAllExamples()[0];
            if (sumEx) {
                loadGraphData(sumEx.graph, true);
                window.FlowExecutor.runAllFast();
            }
        } else if (testMode === 'loop_executed' && window.FlowExamples) {
            const loopEx = window.FlowExamples.getAllExamples()[1];
            if (loopEx) {
                loadGraphData(loopEx.graph, true);
                window.FlowExecutor.runAllFast();
            }
        } else if (testMode === 'editor') {
            const procNode = nodes.find(n => n.type === 'process');
            if (procNode) window.FlowEditor.openNodeEditor(procNode);
        } else if (testMode === 'settings') {
            document.getElementById('btnSettings').click();
        } else if (testMode === 'teacher_unlocked') {
            document.getElementById('btnSettings').click();
            document.getElementById('tabBtnTeacherSettings').click();
            document.getElementById('teacherPasswordInput').value = 'FlowChart';
            document.getElementById('btnUnlockTeacher').click();
        }
    }

    window.FlowCanvas = {
        renderAll,
        loadGraphData,
        exportGraphData,
        selectNode,
        saveHistoryState
    };

    // بدء تشغيل كافة وحدات التطبيق عند جاهزية الصفحة
    window.addEventListener('DOMContentLoaded', () => {
        window.AppSettings.initSettingsUI();
        window.FlowExamples.initExamplesModal();
        window.FlowEditor.initEditorModal();
        window.FlowExecutor.initExecutorControls();
        initCanvasInteractions();
    });
})();
