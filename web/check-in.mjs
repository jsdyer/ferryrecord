export function clock(value, offset) {
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(value) || !Number.isInteger(offset)) return '';
  const [hour, minute] = value.split(':').map(Number);
  const total = hour * 60 + minute + offset;
  const time = ((total % 1440) + 1440) % 1440;
  const pad = n => String(n).padStart(2, '0');
  return pad(Math.floor(time / 60)) + ':' + pad(time % 60)
    + (total < 0 ? ' previous day' : total >= 1440 ? ' next day' : '');
}

if (typeof document !== 'undefined') {
  for (const planner of document.querySelectorAll('[data-crossing-clock]')) {
    const departure = planner.querySelector('input');
    const update = () => {
      for (const item of planner.querySelectorAll('[data-offset]')) {
        item.textContent = clock(departure.value, Number(item.dataset.offset)) || 'Enter a time';
      }
    };
    departure.addEventListener('input', update);
    update();
    planner.hidden = false;
  }
}
