// ROC se consulta como equipo independiente de las demás áreas.
export function bindExclusiveRoc(root = document) {
  for (const picker of root.querySelectorAll('details.rf')) {
    if (picker.dataset.rocExclusive) continue;
    const boxes = [...picker.querySelectorAll('input[type="checkbox"][name="rol"]')];
    picker.dataset.rocExclusive = 'true';
    const isRoc = box => box.value.trim().toUpperCase() === 'ROC';
    const selection = picker.querySelector('.role-filter-selection');
    const update = () => {
      if (!selection) return;
      const checked = boxes.filter(box => box.checked);
      selection.textContent = checked.some(isRoc) ? 'solo ROC' : checked.length ? `${checked.length} ${checked.length === 1 ? 'área' : 'áreas'}` : 'sin áreas';
    };
    picker.addEventListener('toggle', () => {
      if (picker.open) for (const other of root.querySelectorAll('details.rf, details.pf')) {
        if (other !== picker) other.open = false;
      }
    });
    root.addEventListener('pointerdown', event => {if (!picker.contains(event.target)) picker.open = false;});
    picker.addEventListener('keydown', event => {
      if (event.key === 'Escape' && picker.open) {
        event.preventDefault(); picker.open = false; picker.querySelector('summary').focus();
      }
    });
    for (const box of boxes) {
      box.addEventListener('change', () => {
        if (!box.checked) {update(); return;}
        for (const other of boxes) {
          if (other !== box && (isRoc(box) || isRoc(other))) other.checked = false;
        }
        update();
      });
    }
  }
}
