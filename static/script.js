// จำกัดให้เลือกแนวได้ไม่เกิน 3 แนว
const inputs = [...document.querySelectorAll('input[name="genre"]')];
const counter = document.getElementById('genre-count');
function update(changed) {
  if (changed && inputs.filter(el => el.checked).length > 3) changed.checked = false;
  if (counter) counter.textContent = `เลือกแล้ว ${inputs.filter(el => el.checked).length}/3 แนว`;
}
inputs.forEach(el => el.addEventListener('change', () => update(el)));
update();
