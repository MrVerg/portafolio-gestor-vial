// Configuración básica
const API_URL = '/api/roads';

const map = L.map('map', {
    zoomControl: false // Lo moveremos o ajustaremos si es necesario
}).setView([-36.56, -72.05], 11);

L.control.zoom({ position: 'topleft' }).addTo(map);

// Mapa base (OSM)
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '© OpenStreetMap'
}).addTo(map);

// Variables globales
let geoJsonLayer = null;
let allFeatures = [];
let currentFeature = null;

// Referencias UI
const detailsPanel = document.getElementById('detailsSidebar');
const closeDetailsBtn = document.getElementById('closeDetails');

// Helper para formato (coma decimal)
function formatNumber(num) {
    if (num === null || num === undefined || num === '') return '0';
    return String(num).replace('.', ',');
}

// Cargar datos al inicio
async function loadData() {
    const listContainer = document.getElementById('roadsList');
    listContainer.innerHTML = '<div class="loading-spinner">Cargando inventario...</div>';

    try {
        const response = await fetch(API_URL);
        if (!response.ok) throw new Error('Error en API');

        const data = await response.json();
        renderMapFeatures(data);
        updateStats(data.features);

        // Verificar si hay una obra seleccionada desde el dashboard
        const selectedId = localStorage.getItem('selectedProjectId');
        if (selectedId) {
            localStorage.removeItem('selectedProjectId');
            const found = data.features.find(f => f.properties.id == selectedId);
            if (found) {
                setTimeout(() => selectFeature(found), 500);
            }
        }
    } catch (error) {
        console.error("Error cargando datos:", error);
        listContainer.innerHTML = '<div class="error-msg">Error cargando inventario.</div>';
    }
}

function renderMapFeatures(geoJsonData) {
    if (geoJsonLayer) map.removeLayer(geoJsonLayer);

    allFeatures = geoJsonData.features;

    geoJsonLayer = L.geoJSON(geoJsonData, {
        style: function (feature) {
            return { color: "#3498db", weight: 5, opacity: 0.8 };
        },
        onEachFeature: function (feature, layer) {
            // Hover effect
            layer.on('mouseover', function () {
                this.setStyle({ weight: 7, color: '#e74c3c' });
            });
            layer.on('mouseout', function () {
                geoJsonLayer.resetStyle(this);
            });

            layer.on('click', function (e) {
                openDetailsPanel(feature.properties);
                L.DomEvent.stopPropagation(e);
            });

            if (feature.properties && feature.properties.rol) {
                layer.bindTooltip(feature.properties.rol, { sticky: true });
            }
        }
    }).addTo(map);

    renderSidebarList(allFeatures);
}

function renderSidebarList(features) {
    const listContainer = document.getElementById('roadsList');
    listContainer.innerHTML = '';

    if (features.length === 0) {
        listContainer.innerHTML = '<div class="error-msg">No hay resultados.</div>';
        return;
    }

    features.forEach(f => {
        const props = f.properties;
        const item = document.createElement('div');
        item.className = 'road-item';
        item.innerHTML = `
            <div class="road-rol">${props.rol || 'S/N'}</div>
            <div class="road-desc">${props.nombre_proyecto || 'Sin nombre'}</div>
        `;

        item.addEventListener('click', () => {
            selectFeature(f);
        });

        listContainer.appendChild(item);
    });
}

function selectFeature(feature) {
    // 1. Abrir panel
    openDetailsPanel(feature.properties);

    // 2. Zoom inteligente (considerando el panel derecho)
    if (feature.geometry) {
        const layer = geoJsonLayer.getLayers().find(l => l.feature === feature);
        if (layer) {
            // Ajustar vista para liberar espacio a la derecha
            const bounds = layer.getBounds();
            map.fitBounds(bounds, {
                paddingBottomRight: [400, 0], // Reservar 400px a la derecha
                maxZoom: 14
            });
            layer.openTooltip();
        }
    }
}

// Búsqueda
document.getElementById('searchInput').addEventListener('input', (e) => {
    const term = e.target.value.toLowerCase();
    const filtered = allFeatures.filter(f =>
        (f.properties.rol || '').toLowerCase().includes(term) ||
        (f.properties.nombre_proyecto || '').toLowerCase().includes(term) ||
        (f.properties.contratista || '').toLowerCase().includes(term)
    );
    renderSidebarList(filtered);

    if (geoJsonLayer) {
        geoJsonLayer.clearLayers();
        geoJsonLayer.addData({ type: "FeatureCollection", features: filtered });
    }
});

function updateStats(features) {
    document.getElementById('totalObras').textContent = features.length;
    const totalKm = features.reduce((acc, curr) => {
        return acc + (parseFloat(curr.properties.km_excel) || 0);
    }, 0);
    // Para totales usamos 2 decimales fijos, con coma
    document.getElementById('totalKms').textContent = totalKm.toFixed(2).replace('.', ',');
}

// --- PANEL LATERAL DERECHO (DETALLES) ---

function resetInlineEdits() {
    document.querySelectorAll('.inline-edit-wrapper').forEach(el => el.remove());
    document.querySelectorAll('.btn-inline-edit').forEach(el => el.style.display = '');
    Object.values(fieldMap).forEach(config => {
        const el = document.getElementById(config.id);
        if (el) el.style.display = '';
    });
}

function openDetailsPanel(props) {
    resetInlineEdits();
    currentFeature = props;

    document.getElementById('statusBadge').textContent = props.estado || 'En Ejecución';

    document.getElementById('detailRol').textContent = props.rol || 'Sin Rol';
    document.getElementById('detailNombre').textContent = props.nombre_proyecto || 'No definido';
    document.getElementById('detailKm').textContent = formatNumber(props.km_excel) + ' km';
    document.getElementById('detailContratista').textContent = props.contratista || 'No asignado';

    let fecha = props.fecha_inicio;
    if (fecha && fecha.includes('T')) fecha = fecha.split('T')[0];
    document.getElementById('detailFecha').textContent = fecha || '--';

    // MOP
    document.getElementById('detailCarpeta').textContent = props.mop_carpeta || '--';
    document.getElementById('detailComuna').textContent = props.comuna || '--';
    document.getElementById('detailRegion').textContent = props.mop_region || '--';

    // Financiero
    document.getElementById('detailItem').textContent = props.item_codigo || '--';
    document.getElementById('detailPartida').textContent = props.partida_nombre || '--';

    // Formato Moneda (CLP)
    const formatCurrency = (amount) => {
        return new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP' }).format(amount || 0);
    };

    const precio = props.total_neto || 0;
    document.getElementById('detailTotal').textContent = formatCurrency(precio);

    // Renderizar desgloses
    renderMateriales(props.materiales || [], props.total_materiales || 0);
    renderMaquinarias(props.maquinarias || [], props.total_maquinarias || 0);
    renderManoObra(props.mano_obra || [], props.total_mano_obra || 0);
    renderOtrosCostos(props.gastos_generales_monto || 0, props.utilidades_monto || 0);

    detailsPanel.classList.remove('hidden');
}

function renderMateriales(materiales, total) {
    const formatCurrency = (amount) => new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP' }).format(amount || 0);

    document.getElementById('totalMateriales').textContent = formatCurrency(total);
    const container = document.getElementById('materialesList');

    if (!materiales || materiales.length === 0) {
        container.innerHTML = '<p style="color: #999; text-align: center; padding: 20px;">No hay materiales registrados</p>';
        return;
    }

    container.innerHTML = materiales.map((m, idx) => `
        <div class="cost-item">
            <div class="cost-item-name">${m.nombre}</div>
            <div class="cost-item-detail">${formatNumber(m.cantidad)} ${m.unidad}</div>
            <div class="cost-item-detail">x ${formatCurrency(m.precio_unitario)}</div>
            <div class="cost-item-total">${formatCurrency(m.total)}</div>
            <div class="cost-item-actions">
                <button class="btn-item-action edit" onclick="editItem('materiales', ${idx})" title="Editar">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
                </button>
                <button class="btn-item-action delete" onclick="deleteItem('materiales', ${idx})" title="Eliminar">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                </button>
            </div>
        </div>
    `).join('');
}

function renderMaquinarias(maquinarias, total) {
    const formatCurrency = (amount) => new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP' }).format(amount || 0);

    document.getElementById('totalMaquinarias').textContent = formatCurrency(total);
    const container = document.getElementById('maquinariasList');

    if (!maquinarias || maquinarias.length === 0) {
        container.innerHTML = '<p style="color: #999; text-align: center; padding: 20px;">No hay maquinarias registradas</p>';
        return;
    }

    container.innerHTML = maquinarias.map((m, idx) => `
        <div class="cost-item">
            <div class="cost-item-name">${m.nombre}</div>
            <div class="cost-item-detail">${formatNumber(m.rendimiento)} ${m.unidad}</div>
            <div class="cost-item-detail">x ${formatCurrency(m.precio_unitario)}</div>
            <div class="cost-item-total">${formatCurrency(m.total)}</div>
            <div class="cost-item-actions">
                <button class="btn-item-action edit" onclick="editItem('maquinarias', ${idx})" title="Editar">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
                </button>
                <button class="btn-item-action delete" onclick="deleteItem('maquinarias', ${idx})" title="Eliminar">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                </button>
            </div>
        </div>
    `).join('');
}

function renderManoObra(manoObra, total) {
    const formatCurrency = (amount) => new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP' }).format(amount || 0);

    document.getElementById('totalManoObra').textContent = formatCurrency(total);
    const container = document.getElementById('manoObraList');

    if (!manoObra || manoObra.length === 0) {
        container.innerHTML = '<p style="color: #999; text-align: center; padding: 20px;">No hay mano de obra registrada</p>';
        return;
    }

    container.innerHTML = manoObra.map((m, idx) => `
        <div class="cost-item">
            <div class="cost-item-name">${m.tipo || m.nombre}</div>
            <div class="cost-item-detail">${formatNumber(m.rendimiento || m.cantidad)} ${m.unidad}</div>
            <div class="cost-item-detail">x ${formatCurrency(m.precio_unitario)}</div>
            <div class="cost-item-total">${formatCurrency(m.total)}</div>
            <div class="cost-item-actions">
                <button class="btn-item-action edit" onclick="editItem('manoObra', ${idx})" title="Editar">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
                </button>
                <button class="btn-item-action delete" onclick="deleteItem('manoObra', ${idx})" title="Eliminar">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
                </button>
            </div>
        </div>
    `).join('');
}

function renderOtrosCostos(gastosGenerales, utilidades) {
    const formatCurrency = (amount) => new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP' }).format(amount || 0);

    document.getElementById('gastosGenerales').textContent = formatCurrency(gastosGenerales);
    document.getElementById('utilidades').textContent = formatCurrency(utilidades);
}

// Funcion para expandir/colapsar cards
function toggleCostCard(cardName) {
    const body = document.getElementById(`${cardName}-body`);
    const icon = document.getElementById(`${cardName}-icon`);

    if (body.classList.contains('expanded')) {
        body.classList.remove('expanded');
        icon.classList.remove('expanded');
        body.style.display = 'none';
    } else {
        body.classList.add('expanded');
        icon.classList.add('expanded');
        body.style.display = 'block';
    }
}

// --- CRUD DE ITEMS FINANCIEROS ---

const itemModal = document.getElementById('itemModal');
const itemForm = document.getElementById('itemForm');

function openAddItemModal(type) {
    document.getElementById('itemType').value = type;
    document.getElementById('itemIndex').value = -1;
    document.getElementById('itemForm').reset();
    document.getElementById('itemTotalDisplay').value = '';

    const titles = {
        'materiales': 'Agregar Material',
        'maquinarias': 'Agregar Maquinaria',
        'manoObra': 'Agregar Mano de Obra'
    };
    const nameLabels = {
        'materiales': 'Nombre del Material',
        'maquinarias': 'Nombre del Equipo',
        'manoObra': 'Tipo de Personal'
    };
    const cantLabels = {
        'materiales': 'Cantidad',
        'maquinarias': 'Rendimiento',
        'manoObra': 'Rendimiento'
    };

    document.getElementById('itemModalTitle').textContent = titles[type] || 'Agregar Item';
    document.getElementById('itemNameLabel').textContent = nameLabels[type] || 'Nombre';
    document.getElementById('itemCantidadLabel').textContent = cantLabels[type] || 'Cantidad';

    itemModal.classList.remove('hidden');
}

function editItem(type, index) {
    const propKey = type === 'manoObra' ? 'mano_obra' : type;
    const items = currentFeature[propKey] || [];
    const item = items[index];

    if (!item) return;

    document.getElementById('itemType').value = type;
    document.getElementById('itemIndex').value = index;
    document.getElementById('itemName').value = item.nombre || item.tipo || '';
    document.getElementById('itemUnidad').value = item.unidad || '';
    document.getElementById('itemCantidad').value = item.cantidad || item.rendimiento || 0;
    document.getElementById('itemPrecio').value = item.precio_unitario || 0;
    document.getElementById('itemTotalDisplay').value = formatNumber(item.total || 0);

    const titles = {
        'materiales': 'Editar Material',
        'maquinarias': 'Editar Maquinaria',
        'manoObra': 'Editar Mano de Obra'
    };
    document.getElementById('itemModalTitle').textContent = titles[type] || 'Editar Item';

    itemModal.classList.remove('hidden');
}

function closeItemModal() {
    itemModal.classList.add('hidden');
}

async function deleteItem(type, index) {
    if (!confirm('¿Esta seguro de eliminar este item?')) return;

    const propKey = type === 'manoObra' ? 'mano_obra' : type;
    const items = currentFeature[propKey] || [];

    items.splice(index, 1);
    currentFeature[propKey] = items;

    // Recalcular totales
    recalculateTotals();

    // Guardar en backend
    await saveCurrentFeature();

    // Re-renderizar
    refreshCostCards();
}

// Calcular total automaticamente
document.getElementById('itemCantidad')?.addEventListener('input', calculateItemTotal);
document.getElementById('itemPrecio')?.addEventListener('input', calculateItemTotal);

function calculateItemTotal() {
    const cantidad = parseFloat(document.getElementById('itemCantidad').value) || 0;
    const precio = parseFloat(document.getElementById('itemPrecio').value) || 0;
    const total = cantidad * precio;
    document.getElementById('itemTotalDisplay').value = formatNumber(total);
}

itemForm?.addEventListener('submit', async (e) => {
    e.preventDefault();

    const type = document.getElementById('itemType').value;
    const index = parseInt(document.getElementById('itemIndex').value);
    const propKey = type === 'manoObra' ? 'mano_obra' : type;

    const cantidad = parseFloat(document.getElementById('itemCantidad').value) || 0;
    const precio = parseFloat(document.getElementById('itemPrecio').value) || 0;

    const newItem = {
        nombre: document.getElementById('itemName').value,
        unidad: document.getElementById('itemUnidad').value,
        cantidad: cantidad,
        rendimiento: cantidad,
        precio_unitario: precio,
        total: cantidad * precio
    };

    // Para mano de obra usamos "tipo" en lugar de "nombre"
    if (type === 'manoObra') {
        newItem.tipo = newItem.nombre;
    }

    if (!currentFeature[propKey]) {
        currentFeature[propKey] = [];
    }

    if (index === -1) {
        currentFeature[propKey].push(newItem);
    } else {
        currentFeature[propKey][index] = newItem;
    }

    recalculateTotals();
    await saveCurrentFeature();
    refreshCostCards();
    closeItemModal();
});

function recalculateTotals() {
    const calcTotal = (items) => (items || []).reduce((sum, i) => sum + (i.total || 0), 0);

    currentFeature.total_materiales = calcTotal(currentFeature.materiales);
    currentFeature.total_maquinarias = calcTotal(currentFeature.maquinarias);
    currentFeature.total_mano_obra = calcTotal(currentFeature.mano_obra);

    const subtotal = currentFeature.total_materiales + currentFeature.total_maquinarias + currentFeature.total_mano_obra;
    currentFeature.subtotal = subtotal;

    // Calcular gastos generales y utilidades si hay porcentajes
    const ggPct = currentFeature.gastos_generales_porcentaje || 0;
    const utilPct = currentFeature.utilidades_porcentaje || 0;

    currentFeature.gastos_generales_monto = subtotal * ggPct;
    currentFeature.utilidades_monto = subtotal * utilPct;
    currentFeature.total_neto = subtotal + currentFeature.gastos_generales_monto + currentFeature.utilidades_monto;
}

async function saveCurrentFeature() {
    try {
        const res = await fetch(`/api/roads/${currentFeature.id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ properties: currentFeature })
        });

        if (!res.ok) {
            console.error('Error guardando cambios');
        }
    } catch (err) {
        console.error('Error de red:', err);
    }
}

function refreshCostCards() {
    const formatCurrency = (amount) => new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP' }).format(amount || 0);

    renderMateriales(currentFeature.materiales || [], currentFeature.total_materiales || 0);
    renderMaquinarias(currentFeature.maquinarias || [], currentFeature.total_maquinarias || 0);
    renderManoObra(currentFeature.mano_obra || [], currentFeature.total_mano_obra || 0);
    renderOtrosCostos(currentFeature.gastos_generales_monto || 0, currentFeature.utilidades_monto || 0);

    document.getElementById('detailTotal').textContent = formatCurrency(currentFeature.total_neto || 0);
}


function closeDetails() {
    detailsPanel.classList.add('hidden');
    currentFeature = null;
    // Restaurar centro mapa si se desea
    map.invalidateSize();
}

closeDetailsBtn.addEventListener('click', closeDetails);

// --- PDF EXPORT ---
// --- PDF EXPORT ---
document.getElementById('pdfBtn').addEventListener('click', () => {
    if (!currentFeature) return;

    // 1. Clonar el elemento para no afectar la vista actual
    const originalElement = document.getElementById('printableArea');
    const clone = originalElement.cloneNode(true);

    // 2. Preparar el clon para exportación
    clone.classList.add('pdf-export-mode');

    // Asegurar que cards estén expandidas en el clon (aunque CSS ya fuerza display:block)
    // Eliminamos clases que podrían interferir
    clone.querySelectorAll('.cost-card-body').forEach(el => {
        el.style.display = 'block';
        el.classList.add('expanded');
    });

    // 3. Crear contenedor temporal fuera de pantalla
    const container = document.createElement('div');
    container.style.position = 'absolute';
    container.style.left = '-9999px';
    container.style.top = '0';
    container.style.width = '800px'; // Ancho fijo para simular carta
    container.appendChild(clone);
    document.body.appendChild(container);

    const rol = currentFeature.rol || 'Ficha';

    // 4. Configuración PDF
    const opt = {
        margin: [10, 15, 10, 15], // top, left, bottom, right (mm)
        filename: `Ficha_Tecnica_${rol}.pdf`,
        image: { type: 'jpeg', quality: 0.98 },
        html2canvas: {
            scale: 2,
            useCORS: true,
            logging: false,
            letterRendering: true
        },
        jsPDF: { unit: 'mm', format: 'letter', orientation: 'portrait' }
    };

    // 5. Generar y limpiar
    html2pdf().set(opt).from(clone).save().then(() => {
        document.body.removeChild(container);
    }).catch(err => {
        console.error("Error generando PDF", err);
        document.body.removeChild(container);
    });
});


// --- LÓGICA CRUD (Igual que antes pero apuntando al panel) ---

// DELETE (Desde el panel derecho)
document.getElementById('deleteBtn').addEventListener('click', async () => {
    if (!currentFeature || !confirm(`¿Eliminar la obra ${currentFeature.rol}?`)) return;
    try {
        const res = await fetch(`${API_URL}/${currentFeature.id}`, { method: 'DELETE' });
        if (res.ok) {
            closeDetails();
            loadData();
        } else {
            alert('Error eliminando elemento');
        }
    } catch (e) {
        alert('Error de red al eliminar');
    }
});

// FORMULARIO (SOLO PARA NUEVA OBRA)
const formModal = document.getElementById('formModal');
const closeFormBtn = document.getElementById('closeFormModal');
const cancelFormBtn = document.getElementById('cancelFormBtn');
const roadForm = document.getElementById('roadForm');

function openForm(mode) {
    if (mode === 'edit') return; // Deprecated for inline edit

    formModal.classList.remove('hidden');
    formModal.style.display = 'flex';

    document.getElementById('formTitle').textContent = 'Nueva Obra';
    document.getElementById('roadForm').reset();
    document.getElementById('editId').value = '';
}

function closeForm() {
    formModal.style.display = 'none';
    formModal.classList.add('hidden');
}

document.getElementById('addBtn').addEventListener('click', () => openForm('add'));
closeFormBtn.addEventListener('click', closeForm);
cancelFormBtn.addEventListener('click', closeForm);

roadForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('editId').value;
    // Solo para crear nueva obra
    if (id) return;

    const body = {
        rol: document.getElementById('editRol').value,
        nombre_proyecto: document.getElementById('editNombre').value,
        km_excel: document.getElementById('editKm').value,
        contratista: document.getElementById('editContratista').value,
        fecha_inicio: document.getElementById('editFecha').value,
        estado: 'En Ejecución' // Default
    };

    try {
        const res = await fetch(API_URL, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        });

        if (res.ok) {
            const savedFeature = await res.json();
            closeForm();
            await loadData();
            const found = allFeatures.find(f => f.properties.id === savedFeature.properties.id);
            if (found) selectFeature(found);
        } else {
            alert('Error guardando datos');
        }
    } catch (e) {
        console.error(e);
        alert('Error de conexión');
    }
});

// --- EDICIÓN EN LÍNEA (INLINE EDIT) ---

const fieldMap = {
    'rol': { prop: 'rol', id: 'detailRol' },
    'nombre': { prop: 'nombre_proyecto', id: 'detailNombre' },
    'km': { prop: 'km_excel', id: 'detailKm', type: 'number' },
    'fecha': { prop: 'fecha_inicio', id: 'detailFecha', type: 'date' },
    'contratista': { prop: 'contratista', id: 'detailContratista' },
    'estado': { prop: 'estado', id: 'statusBadge' }
};

function inlineEdit(field) {
    if (!currentFeature) return;

    const config = fieldMap[field];
    const container = document.getElementById(config.id).parentElement;

    // Evitar doble render
    if (container.querySelector('.inline-edit-wrapper')) return;

    // Ocultar display actual
    const displayEl = document.getElementById(config.id);
    displayEl.style.display = 'none';

    // Ocultar botón edit original si existe en ese contenedor
    const originalBtn = container.querySelector('.btn-inline-edit');
    if (originalBtn) originalBtn.style.display = 'none';

    // Crear wrapper input
    const wrapper = document.createElement('div');
    wrapper.className = 'inline-edit-wrapper';

    let inputHtml = '';
    const currentValue = currentFeature[config.prop] || '';

    if (field === 'estado') {
        const states = ['En Ejecución', 'Finalizado', 'Paralizado', 'En Licitación'];
        const options = states.map(s => `<option value="${s}" ${s === currentValue ? 'selected' : ''}>${s}</option>`).join('');
        inputHtml = `<select id="input-${field}" class="inline-select">${options}</select>`;
    } else {
        const type = config.type || 'text';
        let val = currentValue;
        if (type === 'date' && val && val.includes('T')) val = val.split('T')[0];
        inputHtml = `<input type="${type}" id="input-${field}" class="inline-input" value="${val}" />`;
    }

    wrapper.innerHTML = `
        ${inputHtml}
        <div class="edit-actions">
            <button class="btn-save-inline" onclick="saveInline('${field}')" title="Guardar">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="20 6 9 17 4 12"/></svg>
            </button>
            <button class="btn-cancel-inline" onclick="cancelInline('${field}')" title="Cancelar">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </button>
        </div>
    `;

    container.appendChild(wrapper);

    // Focus input
    const input = document.getElementById(`input-${field}`);
    if (input) input.focus();

    // Enter key to save (except select)
    if (field !== 'estado') {
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') saveInline(field);
        });
    }
}

async function saveInline(field) {
    const config = fieldMap[field];
    const input = document.getElementById(`input-${field}`);
    let newValue = input.value;

    if (config.type === 'number') {
        newValue = parseFloat(newValue) || 0;
    }

    // Actualizar cache local
    currentFeature[config.prop] = newValue;

    // Actualizar UI
    cancelInline(field); // Esto restaura la vista
    // Pero necesitamos refrescar el valor mostrado
    openDetailsPanel(currentFeature); // Refresca todo el panel con los nuevos datos

    // Guardar backend
    await saveCurrentFeature();

    // Si cambió el Rol o Nombre, actualizar lista lateral
    if (field === 'rol' || field === 'nombre') {
        // Buscar y actualizar item en lista
        // Por simplicidad recargamos lista
        renderSidebarList(allFeatures);
    }
}

function cancelInline(field) {
    const config = fieldMap[field];
    const container = document.getElementById(config.id).parentElement;

    const wrapper = container.querySelector('.inline-edit-wrapper');
    if (wrapper) wrapper.remove();

    const displayEl = document.getElementById(config.id);
    displayEl.style.display = '';

    const originalBtn = container.querySelector('.btn-inline-edit');
    if (originalBtn) originalBtn.style.display = '';
}

// Inicializar
loadData();
