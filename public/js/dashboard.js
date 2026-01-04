// Dashboard Logic
// Dashboard Logic
const API_URL = '/api/roads';

let allProjects = [];
let filteredProjects = [];
let currentPage = 1;
const projectsPerPage = 20;

// Charts
let costDistributionChart = null;
let topProjectsChart = null;

// Helper para formato de moneda
function formatCurrency(amount) {
    return new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP' }).format(amount || 0);
}

// Helper para formato de número
function formatNumber(num, decimals = 2) {
    if (num === null || num === undefined || num === '') return '0';
    const rounded = typeof num === 'number' ? num.toFixed(decimals) : parseFloat(num).toFixed(decimals);
    return String(rounded).replace('.', ',');
}

// Cargar datos
async function loadDashboardData() {
    // Debug visible para el usuario
    document.getElementById('totalObras').innerHTML = '<div class="loading-spinner">...</div>';

    try {
        const response = await fetch(API_URL);
        if (!response.ok) throw new Error('Error en API: status ' + response.status);

        const data = await response.json();

        if (!data.features) {
            throw new Error("Formato de datos incorrecto: falta 'features'");
        }

        allProjects = data.features.map(f => f.properties);
        filteredProjects = [...allProjects];

        // 1. Render Table FIRST (Priority)
        try {
            renderTable();
        } catch (tableErr) {
            console.error("Error rendering table:", tableErr);
        }

        // 2. Metrics (Independent)
        try {
            calculateAndRenderMetrics();
        } catch (metricsErr) {
            console.error("Error metrics:", metricsErr);
        }

        // 3. Charts (Independent)
        try {
            renderCharts();
        } catch (e) {
            console.warn("Error rendering charts:", e);
        }
    } catch (error) {
        console.error('Error cargando datos:', error);
        alert('Error cargando datos del dashboard: ' + error.message);
    }
}
// Calcular y renderizar métricas
function calculateAndRenderMetrics() {
    const totalObras = allProjects.length;
    const inversionTotal = allProjects.reduce((sum, p) => sum + (p.total_neto || 0), 0);
    const promedioObra = totalObras > 0 ? inversionTotal / totalObras : 0;
    const kmTotales = allProjects.reduce((sum, p) => sum + (p.km_excel || 0), 0);

    document.getElementById('totalObras').textContent = totalObras;
    document.getElementById('inversionTotal').textContent = formatCurrency(inversionTotal);
    document.getElementById('promedioObra').textContent = formatCurrency(promedioObra);
    document.getElementById('kmTotales').textContent = formatNumber(kmTotales, 2) + ' km';
}

// Renderizar gráficos
function renderCharts() {
    renderCostDistributionChart();
    renderTopProjectsChart();
}

// Gráfico de distribución de costos
function renderCostDistributionChart() {
    const totalMateriales = allProjects.reduce((sum, p) => sum + (p.total_materiales || 0), 0);
    const totalMaquinarias = allProjects.reduce((sum, p) => sum + (p.total_maquinarias || 0), 0);
    const totalManoObra = allProjects.reduce((sum, p) => sum + (p.total_mano_obra || 0), 0);
    const totalGastosGenerales = allProjects.reduce((sum, p) => sum + (p.gastos_generales_monto || 0), 0);
    const totalUtilidades = allProjects.reduce((sum, p) => sum + (p.utilidades_monto || 0), 0);

    const ctx = document.getElementById('costDistributionChart').getContext('2d');

    if (costDistributionChart) {
        costDistributionChart.destroy();
    }

    costDistributionChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Materiales', 'Maquinarias', 'Mano de Obra', 'Gastos Generales', 'Utilidades'],
            datasets: [{
                data: [totalMateriales, totalMaquinarias, totalManoObra, totalGastosGenerales, totalUtilidades],
                backgroundColor: [
                    '#3498db',
                    '#1abc9c',
                    '#2c3e50',
                    '#7f8c8d',
                    '#34495e'
                ],
                borderWidth: 2,
                borderColor: '#fff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 15,
                        font: {
                            size: 12
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function (context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return `${label}: ${formatCurrency(value)} (${percentage}%)`;
                        }
                    }
                }
            }
        }
    });
}

// Gráfico de top 10 obras
function renderTopProjectsChart() {
    const sorted = [...allProjects]
        .sort((a, b) => (b.total_neto || 0) - (a.total_neto || 0))
        .slice(0, 10);

    const labels = sorted.map(p => p.rol || 'S/N');
    const data = sorted.map(p => p.total_neto || 0);

    const ctx = document.getElementById('topProjectsChart').getContext('2d');

    if (topProjectsChart) {
        topProjectsChart.destroy();
    }

    topProjectsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Presupuesto',
                data: data,
                backgroundColor: 'rgba(44, 62, 80, 0.85)',
                borderColor: 'rgba(44, 62, 80, 1)',
                borderWidth: 1,
                borderRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function (context) {
                            return formatCurrency(context.parsed.y);
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function (value) {
                            return formatCurrency(value);
                        }
                    }
                }
            }
        }
    });
}
// Renderizar tabla
function renderTable() {
    const start = (currentPage - 1) * projectsPerPage;
    const end = start + projectsPerPage;
    const pageProjects = filteredProjects.slice(start, end);

    const tbody = document.getElementById('projectsTableBody');
    if (!tbody) {
        console.error("No se encontró tbody id='projectsTableBody'");
        return;
    }

    tbody.innerHTML = '';

    if (pageProjects.length === 0) {
        console.log("No hay proyectos para mostrar en esta página");
        tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; padding: 40px; color: #999;">No se encontraron obras (0 resultados)</td></tr>';
        return;
    }

    pageProjects.forEach(project => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${project.rol || 'S/N'}</td>
            <td>${project.nombre_proyecto || 'Sin nombre'}</td>
            <td>${formatNumber(project.km_excel || 0, 2)} km</td>
            <td>${formatCurrency(project.total_neto || 0)}</td>
            <td>${project.contratista || 'No asignado'}</td>
            <td>${project.comuna || '--'}</td>
        `;

        row.addEventListener('click', () => {
            // Guardar ID en localStorage y redirigir al mapa
            localStorage.setItem('selectedProjectId', project.id);
            window.location.href = 'index.html';
        });

        tbody.appendChild(row);
    });

    updatePagination();
}

// Actualizar paginación
function updatePagination() {
    const totalPages = Math.ceil(filteredProjects.length / projectsPerPage);
    const showing = Math.min(currentPage * projectsPerPage, filteredProjects.length);
    const from = ((currentPage - 1) * projectsPerPage) + 1;

    document.getElementById('pageInfo').textContent = `Mostrando ${from}-${showing} de ${filteredProjects.length} obras (Página ${currentPage} de ${totalPages})`;

    document.getElementById('prevPage').disabled = currentPage === 1;
    document.getElementById('nextPage').disabled = currentPage === totalPages || totalPages === 0;
}

// Búsqueda
document.getElementById('tableSearch').addEventListener('input', (e) => {
    const term = e.target.value.toLowerCase();

    filteredProjects = allProjects.filter(p =>
        (p.rol || '').toLowerCase().includes(term) ||
        (p.nombre_proyecto || '').toLowerCase().includes(term) ||
        (p.contratista || '').toLowerCase().includes(term) ||
        (p.comuna || '').toLowerCase().includes(term)
    );

    currentPage = 1;
    renderTable();
});

// Ordenamiento
document.getElementById('sortBy').addEventListener('change', (e) => {
    const sortBy = e.target.value;

    filteredProjects.sort((a, b) => {
        switch (sortBy) {
            case 'rol':
                return (a.rol || '').localeCompare(b.rol || '');
            case 'nombre':
                return (a.nombre_proyecto || '').localeCompare(b.nombre_proyecto || '');
            case 'presupuesto':
                return (b.total_neto || 0) - (a.total_neto || 0);
            case 'km':
                return (b.km_excel || 0) - (a.km_excel || 0);
            default:
                return 0;
        }
    });

    currentPage = 1;
    renderTable();
});

// Paginación
document.getElementById('prevPage').addEventListener('click', () => {
    if (currentPage > 1) {
        currentPage--;
        renderTable();
    }
});

document.getElementById('nextPage').addEventListener('click', () => {
    const totalPages = Math.ceil(filteredProjects.length / projectsPerPage);
    if (currentPage < totalPages) {
        currentPage++;
        renderTable();
    }
});

// --- PDF EXPORT (Reporte GG - Excel Data) ---
document.getElementById('exportPdfBtn').removeEventListener('click', exportDashboardPDF);
document.getElementById('exportPdfBtn').addEventListener('click', exportDashboardPDF);

async function exportDashboardPDF() {
    const btn = document.getElementById('exportPdfBtn');
    const originalText = btn.innerHTML;
    btn.innerHTML = 'Cargando Datos...';
    btn.disabled = true;

    try {
        // 1. Fetch GG Data
        const response = await fetch('./data/gg_data.json');
        if (!response.ok) throw new Error('No se encontró el archivo de datos GG');
        const ggData = await response.json();

        // 2. Clone Container & Apply Excel Mode
        const element = document.querySelector('.dashboard-container');
        const clone = element.cloneNode(true);
        clone.classList.add('excel-report-mode');

        // 3. Clean UI Elements
        const toRemove = clone.querySelectorAll('.app-nav, .table-controls, .pagination, .btn-report, .btn-back, .metrics-section, .charts-section, .dashboard-header');
        toRemove.forEach(el => el.remove());

        // 4. Custom Header
        const dateStr = new Date().toLocaleDateString('es-CL');
        const customHeader = document.createElement('div');
        customHeader.className = 'excel-header';
        customHeader.innerHTML = `
            <h1>Presupuesto Oficial - Red Vial Diguillín</h1>
            <div class="excel-info-grid">
                <div><strong>PROVINCIA:</strong> DIGUILLÍN</div>
                <div><strong>FECHA:</strong> ${dateStr}</div>
                <div><strong>ITEM:</strong> OBRAS VIALES</div>
                <div><strong>GLOSA:</strong> GASTOS GENERALES (DETALLE)</div>
            </div>
        `;
        clone.insertBefore(customHeader, clone.firstChild);

        // 5. Build Specific GG Table
        let tableSection = clone.querySelector('.table-section');
        if (!tableSection) {
            tableSection = document.createElement('div');
            tableSection.className = 'table-section';
            clone.appendChild(tableSection);
        }

        // Rebuild Table Structure for GG Columns
        tableSection.innerHTML = `
            <div class="table-wrapper">
                <table class="projects-table">
                    <thead>
                        <tr>
                            <th style="width: 50px;">Item</th>
                            <th>Descripción</th>
                            <th style="width: 50px;">Unid.</th>
                            <th style="width: 60px;">Cant.</th>
                            <th style="width: 100px;">Precio Unit.</th>
                            <th style="width: 120px;">Total</th>
                        </tr>
                    </thead>
                    <tbody id="pdfTableBody"></tbody>
                </table>
            </div>
        `;

        const tbody = tableSection.querySelector('tbody');

        // Populate Rows from JSON
        ggData.items.forEach(item => {
            const row = document.createElement('tr');

            // Check if it's a subtotal row (no item code, desc is Subtotal)
            const isSubtotal = !item.item && (item.description || '').toLowerCase().includes('subtotal');
            const rowStyle = isSubtotal ? 'font-weight: bold; background-color: #f9f9f9;' : '';

            row.innerHTML = `
                <td style="${rowStyle}">${item.item || ''}</td>
                <td style="${rowStyle}">${item.description || ''}</td>
                <td style="text-align: center; ${rowStyle}">${item.unit || ''}</td>
                <td style="text-align: right; ${rowStyle}">${item.qty ? formatNumber(item.qty, 1) : ''}</td>
                <td style="text-align: right; ${rowStyle}">${item.price ? formatCurrency(item.price) : ''}</td>
                <td style="text-align: right; ${rowStyle}">${item.total ? formatCurrency(item.total) : ''}</td>
            `;
            tbody.appendChild(row);
        });

        // 6. Summary Footer (Totals)
        if (ggData.totals) {
            const footerHtml = `
                <div style="margin-top: 20px; border: 2px solid black; padding: 10px; font-size: 11px;">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 5px;">
                        <strong>VALOR TOTAL GASTOS GENERALES:</strong>
                        <span>${formatCurrency(ggData.totals['VALOR TOTAL GASTOS GENERALES'] || 0)}</span>
                    </div>
                     <div style="display: flex; justify-content: space-between; margin-bottom: 5px;">
                        <strong>VALOR TOTAL UTILIDADES:</strong>
                        <span>${formatCurrency(ggData.totals['VALOR TOTAL UTILIDADES'] || 0)}</span>
                    </div>
                     <div style="display: flex; justify-content: space-between; margin-bottom: 5px;">
                        <strong>IVA (19%):</strong>
                        <span>${formatCurrency(ggData.totals['IVA 19%'] || 78208551)}</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; border-top: 1px solid black; padding-top: 5px; font-size: 12px;">
                        <strong>TOTAL OFERTA:</strong>
                        <strong>${formatCurrency(ggData.totals['TOTAL OFERTA'] || 0)}</strong>
                    </div>
                </div>
            `;
            const footerDiv = document.createElement('div');
            footerDiv.innerHTML = footerHtml;
            clone.appendChild(footerDiv);
        }

        // 7. Temporary Container & Generate
        const container = document.createElement('div');
        container.style.position = 'absolute';
        container.style.left = '-9999px';
        container.style.top = '0';
        container.style.width = '800px';
        container.appendChild(clone);
        document.body.appendChild(container);

        const opt = {
            margin: [10, 10, 10, 10],
            filename: 'Reporte_Gastos_Generales_Diguillin.pdf',
            image: { type: 'jpeg', quality: 0.98 },
            html2canvas: { scale: 2, useCORS: true, logging: false },
            jsPDF: { unit: 'mm', format: 'letter', orientation: 'portrait' },
            pagebreak: { mode: ['avoid-all', 'css', 'legacy'] }
        };

        btn.innerHTML = 'Generando PDF...';
        await html2pdf().set(opt).from(clone).save();
        document.body.removeChild(container);

    } catch (err) {
        console.error("Error PDF Dashboard", err);
        alert("Error generando el reporte: " + err.message);
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

// Inicializar
loadDashboardData();
