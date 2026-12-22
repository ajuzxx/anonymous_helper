// The form on the server also enforces this rule when JavaScript is off.
const byId = id => document.getElementById(id);
if (byId('create')) {
    const independent = byId('id_independent'),
        hints = byId('id_hints_enabled');

    function sync() {
        hints.disabled = independent.checked;
        byId('create').textContent = !hints.disabled && hints.checked ? 'Generate hints' : 'Publish assignment';
    }
    for (const toggle of [independent, hints]) toggle.addEventListener('change', sync);
    sync();
}
// Block a second click while a request is running.
for (const form of document.forms) {
    form.addEventListener('submit', event => {
        if (form.dataset.sent) return event.preventDefault();
        form.dataset.sent = 'true';
        // Keep submitter enabled until the browser serializes its name and value.
        const button = event.submitter;
        if (button && form.dataset.busy) {
            button.dataset.original = button.innerHTML;
            button.textContent = form.dataset.busy;
            button.classList.add('loading');
        }
    });
}
// Browsers can restore an old form when the user clicks Back.
window.addEventListener('pageshow', () => {
    for (const form of document.forms) delete form.dataset.sent;
    for (const button of document.querySelectorAll('.loading')) {
        button.innerHTML = button.dataset.original;
        button.classList.remove('loading');
    }
});

// Django writes the dashboard numbers using its safe json_script filter.
if (byId('chart-data') && window.Chart) {
    const data = JSON.parse(byId('chart-data').textContent);
    const purple = '#554bde',
        teal = '#108879';

    function draw(id, type, labels, datasets, scales) {
        if (!byId(id)) return;
        new Chart(byId(id), {
            type,
            data: {
                labels,
                datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales,
                plugins: {
                    legend: {
                        display: datasets.length > 1,
                        position: 'bottom'
                    }
                }
            }
        });
    }
    draw('baseline', 'radar', data.labels.map(label => label.split(' ')), [{
        data: data.baseline,
        backgroundColor: '#554bde25',
        borderColor: purple,
        pointBackgroundColor: purple
    }], {
        r: {
            min: 0,
            max: 100,
            ticks: {
                stepSize: 25,
                display: false
            },
            pointLabels: {
                font: {
                    size: 12
                }
            }
        }
    });
    const x = {
        ticks: {
            maxRotation: 20,
            callback: function(index) {
                const title = this.getLabelForValue(index);
                return title.length > 14 ? title.slice(0, 12) + '…' : title;
            }
        }
    };
    draw('scores', 'line', data.titles, [{
        label: 'Practice %',
        data: data.practice,
        borderColor: purple,
        backgroundColor: purple,
        spanGaps: true
    }, {
        label: 'Independent %',
        data: data.independent,
        borderColor: teal,
        backgroundColor: teal,
        spanGaps: true
    }], {
        x,
        y: {
            min: 0,
            max: 100
        }
    });
    draw('hints', 'bar', data.hint_titles, [{
        label: 'Hints',
        data: data.hints,
        backgroundColor: purple,
        borderRadius: 6,
        maxBarThickness: 36
    }], {
        x,
        y: {
            min: 0,
            max: 3,
            ticks: {
                stepSize: 1
            }
        }
    });
}
