/**
 * examples.js
 * أمثلة وتمارين المنهج الجاهزة (بما فيها المثالان الموجودان في صور المعلم المرفقة)
 * مع إمكانية إضافة تمارين مخصصة من لوحة المعلم
 */

(function () {
    const TEACHER_EXAMPLES_KEY = 'flowchart_teacher_examples_v1';

    const BUILTIN_EXAMPLES = [
        {
            id: 'ex_sum_two',
            title: '1. جمع عددين وطباعة الناتج',
            badge: 'مثال أساسي (متسلسل)',
            description: 'إدخال قيمتين (أ = 2، ب = 3)، ثم حساب المجموع (ج = أ + ب) وطباعة الناتج (ج).',
            graph: {
                nodes: [
                    {
                        id: 'n_start',
                        type: 'start',
                        x: 290,
                        y: 55,
                        data: { label: 'بداية' }
                    },
                    {
                        id: 'n_input',
                        type: 'input',
                        x: 290,
                        y: 170,
                        data: {
                            vars: [
                                { name: 'أ', mode: 'fixed', value: 2 },
                                { name: 'ب', mode: 'fixed', value: 3 }
                            ]
                        }
                    },
                    {
                        id: 'n_proc',
                        type: 'process',
                        x: 290,
                        y: 285,
                        data: {
                            targetVar: 'ج',
                            leftOperand: 'أ',
                            operator: '+',
                            rightOperand: 'ب'
                        }
                    },
                    {
                        id: 'n_out',
                        type: 'output',
                        x: 290,
                        y: 400,
                        data: {
                            outputType: 'var',
                            varName: 'ج',
                            customText: ''
                        }
                    },
                    {
                        id: 'n_end',
                        type: 'end',
                        x: 290,
                        y: 515,
                        data: { label: 'نهاية' }
                    }
                ],
                connections: [
                    { id: 'c1', from: 'n_start', fromPort: 'out', to: 'n_input' },
                    { id: 'c2', from: 'n_input', fromPort: 'out', to: 'n_proc' },
                    { id: 'c3', from: 'n_proc', fromPort: 'out', to: 'n_out' },
                    { id: 'c4', from: 'n_out', fromPort: 'out', to: 'n_end' }
                ]
            }
        },
        {
            id: 'ex_loop_double',
            title: '2. حلقة مضاعفة العدد حتى يتجاوز 10',
            badge: 'مثال الحلقة التكرارية 🔁',
            description: 'يحسب (ج = أ + ب)، ثم يتحقق هل (ج > 10)؟ إذا كان (لا) يضاعف قيمة أ (أ = أ × 2) ويعيد الحساب.',
            graph: {
                nodes: [
                    {
                        id: 'n_start',
                        type: 'start',
                        x: 345,
                        y: 50,
                        data: { label: 'بداية' }
                    },
                    {
                        id: 'n_input',
                        type: 'input',
                        x: 345,
                        y: 155,
                        data: {
                            vars: [
                                { name: 'أ', mode: 'fixed', value: 2 },
                                { name: 'ب', mode: 'fixed', value: 3 }
                            ]
                        }
                    },
                    {
                        id: 'n_sum',
                        type: 'process',
                        x: 345,
                        y: 262,
                        data: {
                            targetVar: 'ج',
                            leftOperand: 'أ',
                            operator: '+',
                            rightOperand: 'ب'
                        }
                    },
                    {
                        id: 'n_check',
                        type: 'decision',
                        x: 340,
                        y: 372,
                        data: {
                            leftOperand: 'ج',
                            comparator: '>',
                            rightOperand: '10'
                        }
                    },
                    {
                        id: 'n_double',
                        type: 'process',
                        x: 80,
                        y: 384,
                        data: {
                            targetVar: 'أ',
                            leftOperand: 'أ',
                            operator: '*',
                            rightOperand: '2'
                        }
                    },
                    {
                        id: 'n_print',
                        type: 'output',
                        x: 345,
                        y: 508,
                        data: {
                            outputType: 'var',
                            varName: 'ج',
                            customText: ''
                        }
                    },
                    {
                        id: 'n_end',
                        type: 'end',
                        x: 345,
                        y: 615,
                        data: { label: 'نهاية' }
                    }
                ],
                connections: [
                    { id: 'c1', from: 'n_start', fromPort: 'out', to: 'n_input' },
                    { id: 'c2', from: 'n_input', fromPort: 'out', to: 'n_sum' },
                    { id: 'c3', from: 'n_sum', fromPort: 'out', to: 'n_check' },
                    { id: 'c4', from: 'n_check', fromPort: 'no', to: 'n_double' },
                    { id: 'c5', from: 'n_double', fromPort: 'out', to: 'n_sum' },
                    { id: 'c6', from: 'n_check', fromPort: 'yes', to: 'n_print' },
                    { id: 'c7', from: 'n_print', fromPort: 'out', to: 'n_end' }
                ]
            }
        },
        {
            id: 'ex_compare_two',
            title: '3. المقارنة بين عددين وطباعة الأكبر',
            badge: 'مثال التفرع الشرطي 🔀',
            description: 'إدخال عددين (أ = 8، ب = 5) والتحقق من الشرط (هل أ > ب؟) لطباعة العدد الأكبر بينهما.',
            graph: {
                nodes: [
                    {
                        id: 'n_start',
                        type: 'start',
                        x: 410,
                        y: 40,
                        data: { label: 'بداية' }
                    },
                    {
                        id: 'n_input',
                        type: 'input',
                        x: 410,
                        y: 160,
                        data: {
                            vars: [
                                { name: 'أ', mode: 'fixed', value: 8 },
                                { name: 'ب', mode: 'fixed', value: 5 }
                            ]
                        }
                    },
                    {
                        id: 'n_dec',
                        type: 'decision',
                        x: 405,
                        y: 285,
                        data: {
                            leftOperand: 'أ',
                            comparator: '>',
                            rightOperand: 'ب'
                        }
                    },
                    {
                        id: 'n_out_a',
                        type: 'output',
                        x: 410,
                        y: 435,
                        data: {
                            outputType: 'var',
                            varName: 'أ',
                            customText: ''
                        }
                    },
                    {
                        id: 'n_out_b',
                        type: 'output',
                        x: 165,
                        y: 435,
                        data: {
                            outputType: 'var',
                            varName: 'ب',
                            customText: ''
                        }
                    },
                    {
                        id: 'n_end',
                        type: 'end',
                        x: 410,
                        y: 575,
                        data: { label: 'نهاية' }
                    }
                ],
                connections: [
                    { id: 'c1', from: 'n_start', fromPort: 'out', to: 'n_input' },
                    { id: 'c2', from: 'n_input', fromPort: 'out', to: 'n_dec' },
                    { id: 'c3', from: 'n_dec', fromPort: 'yes', to: 'n_out_a' },
                    { id: 'c4', from: 'n_dec', fromPort: 'no', to: 'n_out_b' },
                    { id: 'c5', from: 'n_out_a', fromPort: 'out', to: 'n_end' },
                    { id: 'c6', from: 'n_out_b', fromPort: 'out', to: 'n_end' }
                ]
            }
        },
        {
            id: 'ex_rect_area',
            title: '4. حساب مساحة المستطيل (الطول × العرض)',
            badge: 'تطبيق رياضي 📐',
            description: 'إدخال الطول (س = 6) والعرض (ص = 4) وحساب المساحة (م = س × ص) ثم طباعتها.',
            graph: {
                nodes: [
                    {
                        id: 'n_start',
                        type: 'start',
                        x: 360,
                        y: 45,
                        data: { label: 'بداية' }
                    },
                    {
                        id: 'n_input',
                        type: 'input',
                        x: 360,
                        y: 165,
                        data: {
                            vars: [
                                { name: 'س', mode: 'fixed', value: 6 },
                                { name: 'ص', mode: 'fixed', value: 4 }
                            ]
                        }
                    },
                    {
                        id: 'n_proc',
                        type: 'process',
                        x: 360,
                        y: 290,
                        data: {
                            targetVar: 'ج',
                            leftOperand: 'س',
                            operator: '*',
                            rightOperand: 'ص'
                        }
                    },
                    {
                        id: 'n_out',
                        type: 'output',
                        x: 360,
                        y: 415,
                        data: {
                            outputType: 'var',
                            varName: 'ج',
                            customText: ''
                        }
                    },
                    {
                        id: 'n_end',
                        type: 'end',
                        x: 360,
                        y: 540,
                        data: { label: 'نهاية' }
                    }
                ],
                connections: [
                    { id: 'c1', from: 'n_start', fromPort: 'out', to: 'n_input' },
                    { id: 'c2', from: 'n_input', fromPort: 'out', to: 'n_proc' },
                    { id: 'c3', from: 'n_proc', fromPort: 'out', to: 'n_out' },
                    { id: 'c4', from: 'n_out', fromPort: 'out', to: 'n_end' }
                ]
            }
        }
    ];

    function loadTeacherExamples() {
        try {
            const raw = localStorage.getItem(TEACHER_EXAMPLES_KEY);
            if (!raw) return [];
            return JSON.parse(raw);
        } catch (e) {
            return [];
        }
    }

    function saveTeacherExamples(list) {
        try {
            localStorage.setItem(TEACHER_EXAMPLES_KEY, JSON.stringify(list));
        } catch (e) {}
    }

    function addTeacherExample(title, graphData) {
        const list = loadTeacherExamples();
        list.push({
            id: 'teacher_' + Date.now(),
            title: title,
            badge: 'تمرين المعلم 👨‍🏫',
            description: 'مخطط مضاف بواسطة معلم المادة للتدريب العملي.',
            graph: graphData,
            isCustom: true
        });
        saveTeacherExamples(list);
    }

    function getAllExamples() {
        return [...BUILTIN_EXAMPLES, ...loadTeacherExamples()];
    }

    function initExamplesModal() {
        const modal = document.getElementById('examplesModal');
        const btnOpen = document.getElementById('btnExamples');
        const btnClose1 = document.getElementById('btnCloseExamples');
        const btnClose2 = document.getElementById('btnCloseExamplesFooter');
        const grid = document.getElementById('examplesGrid');

        function renderExamplesList() {
            grid.innerHTML = '';
            const all = getAllExamples();
            all.forEach((ex) => {
                const card = document.createElement('div');
                card.className = 'example-card';
                card.innerHTML = `
                    <span class="example-badge">${ex.badge}</span>
                    <div style="font-size: 15px; font-weight: 800; color: var(--text-primary);">${ex.title}</div>
                    <p style="font-size: 12.5px; color: var(--text-secondary); line-height: 1.5; flex: 1;">${ex.description}</p>
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:6px;">
                        <span style="font-size:12px; font-weight:800; color:var(--accent-primary);">اضغط لفتح المثال ⬅️</span>
                        ${ex.isCustom ? `<button class="quick-act-btn danger btn-del-ex" data-id="${ex.id}" style="color:#ef4444; background:#fee2e2;">حذف</button>` : ''}
                    </div>
                `;

                card.addEventListener('click', (e) => {
                    if (e.target.classList.contains('btn-del-ex')) {
                        e.stopPropagation();
                        const customList = loadTeacherExamples().filter(item => item.id !== ex.id);
                        saveTeacherExamples(customList);
                        renderExamplesList();
                        return;
                    }
                    if (window.FlowCanvas) {
                        window.FlowCanvas.loadGraphData(ex.graph, true);
                        window.AppSettings.setStudentInfo({ projectTitle: ex.title });
                        window.AppSettings.showToast(`تم تحميل "${ex.title}" — اضغط (تشغيل ▶️) لتجربته!`, 'success');
                        modal.classList.remove('open');
                    }
                });

                grid.appendChild(card);
            });
        }

        btnOpen.addEventListener('click', () => {
            renderExamplesList();
            modal.classList.add('open');
        });

        btnClose1.addEventListener('click', () => modal.classList.remove('open'));
        btnClose2.addEventListener('click', () => modal.classList.remove('open'));
    }

    window.FlowExamples = {
        getAllExamples,
        addTeacherExample,
        initExamplesModal
    };
})();
