// จำกัดให้เลือกแนวได้ไม่เกิน 3 แนว
const inputs = [...document.querySelectorAll('input[name="genre"]')];
const counter = document.getElementById('genre-count');
function update(changed) {
  if (changed && inputs.filter(el => el.checked).length > 3) changed.checked = false;
  if (counter) counter.textContent = `เลือกแล้ว ${inputs.filter(el => el.checked).length}/3 แนว`;
}
inputs.forEach(el => el.addEventListener('change', () => update(el)));
update();

// ปุ่มลัดเลือกเวลา
const time = document.querySelector('select[name="minutes"]');
document.querySelectorAll('[data-min]').forEach(b =>
  b.addEventListener('click', () => { time.value = b.dataset.min; }));

// สุ่มทันที: สุ่ม 1 แนว และถ้ายังไม่เลือกแพลตฟอร์มให้เลือกทั้งหมด
document.querySelector('.surprise')?.addEventListener('click', () => {
  inputs.forEach(el => { el.checked = false; });
  inputs[Math.floor(Math.random() * inputs.length)].checked = true;
  const platforms = [...document.querySelectorAll('input[name="provider"]')];
  if (!platforms.some(el => el.checked)) platforms.forEach(el => { el.checked = true; });
  update();
  time.form.requestSubmit();
});
