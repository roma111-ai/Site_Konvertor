const ctx = document.getElementById('landscape').getContext('2d');
for (let x = 0; x < 56; x++) {
  for (let y = 3; y < 49; y++) {
    if (x > 42 && (x * 7 + y * 13) % 17 < x - 42) continue;
    let color = y < 16 ? '#ffad81' : '#ffd08e';
    if ((x - 32) ** 2 + (y - 17) ** 2 < 72) color = '#fff4be';
    if (y > 26 + 6 * Math.sin(x / 6)) color = '#fb765c';
    if (y > 32 - 8 * Math.cos(x / 5)) color = '#9251b3';
    if (y > 39 + 5 * Math.sin(x / 7)) color = '#3041a8';
    ctx.fillStyle = color;
    ctx.fillRect(x, y, 1, 1);
  }
}
for (let x = 55; x < 100; x += 3) {
  const height = Math.round(2 + 17 * Math.abs(Math.sin(x / 5) * Math.cos(x / 9)));
  ctx.fillStyle = x < 72 ? '#9251b3' : '#3041a8';
  ctx.fillRect(x, 26 - height, 2, height * 2);
}
