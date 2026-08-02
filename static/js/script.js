// CaratLens — MyLocker interaction layer

document.addEventListener('DOMContentLoaded', function () {
  // Mobile nav toggle
  const toggle = document.querySelector('.cl-mobile-toggle');
  const links = document.querySelector('.cl-nav-links');
  if (toggle && links) {
    toggle.addEventListener('click', () => links.classList.toggle('open'));
  }

  // Auto-dismiss flash alerts
  document.querySelectorAll('.cl-alert').forEach((el) => {
    setTimeout(() => {
      el.style.transition = 'opacity .4s ease';
      el.style.opacity = '0';
      setTimeout(() => el.remove(), 400);
    }, 5000);
  });

  // File drop preview for admin purchase image upload
  const fileInput = document.getElementById('image');
  const fileDrop = document.getElementById('fileDrop');
  if (fileInput && fileDrop) {
    fileInput.addEventListener('change', function () {
      if (this.files && this.files[0]) {
        fileDrop.querySelector('span').textContent = this.files[0].name;
        fileDrop.classList.add('active');
      }
    });
  }

  // Value history chart (item detail page)
  const chartCanvas = document.getElementById('valueHistoryChart');
  if (chartCanvas && window.Chart) {
    const labels = JSON.parse(chartCanvas.dataset.labels || '[]');
    const values = JSON.parse(chartCanvas.dataset.values || '[]');

    new Chart(chartCanvas, {
      type: 'line',
      data: {
        labels: labels,
        datasets: [{
          label: 'Estimated Value (₹)',
          data: values,
          borderColor: '#c9a961',
          backgroundColor: 'rgba(201,169,97,0.12)',
          tension: 0.35,
          fill: true,
          pointBackgroundColor: '#a5813f',
          pointRadius: 4,
          pointHoverRadius: 6,
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: {
            ticks: { callback: (v) => '₹' + v.toLocaleString('en-IN') },
            grid: { color: 'rgba(20,18,15,0.06)' }
          },
          x: { grid: { display: false } }
        }
      }
    });
  }

  // Admin dashboard mini trend chart
  const adminChartCanvas = document.getElementById('adminOverviewChart');
  if (adminChartCanvas && window.Chart) {
    const labels = JSON.parse(adminChartCanvas.dataset.labels || '[]');
    const values = JSON.parse(adminChartCanvas.dataset.values || '[]');
    new Chart(adminChartCanvas, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{
          label: 'Purchase Value (₹)',
          data: values,
          backgroundColor: '#c9a961',
          borderRadius: 6,
          maxBarThickness: 36,
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { ticks: { callback: (v) => '₹' + v.toLocaleString('en-IN') }, grid: { color: 'rgba(20,18,15,0.06)' } },
          x: { grid: { display: false } }
        }
      }
    });
  }
});
