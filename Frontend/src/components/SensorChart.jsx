import { useEffect, useRef, useState } from 'react';
import Chart from 'chart.js/auto';
import OutlierList from './OutlierList';
import thresholds from '../sensorThresholds.js';
import './SensorChart.css';

function SensorChart({ sensor, triggerUpdate, refreshRate }) {
  const chartRef = useRef();
  const chartInstanceRef = useRef(null);
  const [chartInstance, setChartInstance] = useState(null);
  const [outliers, setOutliers] = useState([]);
  const lastTimestampRef = useRef(null);
  const isFetchingRef = useRef(false);
  const timerRef = useRef(null);
  const [samplingInterval, setSamplingInterval] = useState('180'); // default 2 saniye
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [minValue, setMinValue] = useState('');
  const [maxValue, setMaxValue] = useState('');
  const [filterOpen, setFilterOpen] = useState(false);
  const [isFilterActive, setIsFilterActive] = useState(false);

  const isFilterActiveRef = useRef(false); // ✅ REF: loop kontrolü için garanti

  useEffect(() => {
    initializeChart();
  }, [sensor]);

  useEffect(() => {
    manualUpdate();
  }, [triggerUpdate]);

  useEffect(() => {
    if (isFilterActiveRef.current) {
      clearTimeout(timerRef.current);
      return;
    }
    restartAutoUpdateLoop();
    return () => clearTimeout(timerRef.current);
  }, [refreshRate, isFilterActive]);

  const initializeChart = async () => {
    if (chartInstanceRef.current) {
      chartInstanceRef.current.destroy();
      chartInstanceRef.current = null;
    }

    chartInstanceRef.current = new Chart(chartRef.current, {
      type: 'line',
      data: {
        labels: [],
        datasets: [
          {
            label: `${sensor.toUpperCase()} Data`,
            data: [],
            borderColor: 'rgba(75, 192, 192, 1)',
            backgroundColor: 'rgba(75, 192, 192, 0.2)',
            tension: 0.3,
            fill: true,
            pointRadius: 5,
            pointHoverRadius: 10,
            spanGaps: true,
          },
          {
            label: 'Outliers',
            data: [],
            borderColor: '#FF3B30',
            backgroundColor: '#FF3B30',
            pointRadius: 6,
            pointHoverRadius: 10,
            fill: false,
            showLine: false,
            spanGaps: true,
            tension: 0.3
          },
        ],
      },
      options: {
        responsive: true,
        animation: {
          duration: 500,
          easing: 'linear',
        },
        interaction: { intersect: false, mode: 'index' },
        scales: {
          x: { title: { display: true, text: 'Time' } },
          y: { title: { display: true, text: 'Value' } },
        },
        plugins: {
          legend: {
            onClick: (e, legendItem, legend) => {
              const ci = legend.chart;
              const index = legendItem.datasetIndex;
              const meta = ci.getDatasetMeta(index);
              meta.hidden = meta.hidden === null ? !ci.data.datasets[index].hidden : null;
              const outliersMeta = ci.getDatasetMeta(1);
              const mainMeta = ci.getDatasetMeta(0);
              const onlyOutliersVisible = !outliersMeta.hidden && mainMeta.hidden;
              ci.data.datasets[1].showLine = onlyOutliersVisible;
              ci.update();
            }
          }
        }
      }
    });

    setChartInstance(chartInstanceRef.current);
    await fetchAndUpdateChart(true);
    restartAutoUpdateLoop();
  };

  const restartAutoUpdateLoop = () => {
    if (isFilterActiveRef.current) return; //  %100 loop durur
    clearTimeout(timerRef.current);
    timerRef.current = setTimeout(async () => {
      await fetchAndUpdateChart(false);
      restartAutoUpdateLoop();
    }, refreshRate);
  };

  const manualUpdate = async (withFilters = false) => {
    clearTimeout(timerRef.current);
    await fetchAndUpdateChart(false, true, withFilters);
    if (!isFilterActiveRef.current && !withFilters) {
      restartAutoUpdateLoop();
    }
  };

  const handleApplyFilter = async () => {
    clearTimeout(timerRef.current);
    isFilterActiveRef.current = true;
    setIsFilterActive(true);
    await fetchAndUpdateChart(false, true, true);
  };

  const handleClearFilter = async () => {
    isFilterActiveRef.current = false;
    setIsFilterActive(false);
    setStartDate('');
    setEndDate('');
    setMinValue('');
    setMaxValue('');
    setSamplingInterval('180');
    lastTimestampRef.current = null;
    await initializeChart();
  };

  const fetchAndUpdateChart = async (isInitial = false, manualTrigger = false, withFilters = false) => {
    if (!chartInstanceRef.current || isFetchingRef.current) return;
    if (isFilterActiveRef.current && !withFilters) {
      console.log('⏸️ Auto-loop skip: filtre aktif.');
      return;
    }

    isFetchingRef.current = true;

    try {
      let query = '';
      if (withFilters && (startDate || endDate || minValue || maxValue)) {
        const params = new URLSearchParams();
        if (startDate) params.append('start', new Date(startDate).toISOString());
        if (endDate) params.append('end', new Date(endDate).toISOString());
        if (minValue) params.append('min', minValue);
        if (maxValue) params.append('max', maxValue);
        if (samplingInterval) params.append('interval', samplingInterval);
        query = `?${params.toString()}`;
      }

      const [sensorRes, outlierRes] = await Promise.all([
        fetch(`http://localhost:5000/sensor/${sensor}${query}`),
        fetch(`http://localhost:5000/sensor/${sensor}/outlier${query}`),
      ]);

      const sensorData = await sensorRes.json();
      const outlierData = await outlierRes.json();

      const values = withFilters
        ? sensorData.last_25_data || []
        : sensorData.last_25_data?.reverse() || [];

      const outliersRaw = outlierData.last_25_outliers || [];
      const chart = chartInstanceRef.current;

      if (withFilters) {
        chart.data.datasets[0].pointRadius = 0;
        chart.data.datasets[0].pointHoverRadius = 3;
        chart.data.datasets[1].pointRadius = 3;
        chart.data.datasets[1].pointHoverRadius = 5;

        chart.data.datasets[0].borderWidth = 1; // İnce çizgi
        chart.data.datasets[1].borderWidth = 1;

        const labels = values.map(item => {
          const localDate = new Date(new Date(item.timestamp).getTime() + 3 * 60 * 60 * 1000);
          return localDate.toLocaleTimeString('tr-TR', { hour12: false });
        });
        const data = values.map(item => item.value);
        const outlierTimestamps = new Set(outliersRaw.map(o => o.timestamp));
        const outlierPoints = values.map(item =>
          outlierTimestamps.has(item.timestamp) ? item.value : null
        );
        const filteredOutliers = outliersRaw.filter(o =>
          values.some(v => v.timestamp === o.timestamp)
        );

        chart.data.labels = labels;
        chart.data.datasets[0].data = data;
        chart.data.datasets[1].data = outlierPoints;
        chart.update();
        setOutliers(filteredOutliers);

        return; // ✅ Loop sliding mantığı atlanır
      }

      if (isInitial || !lastTimestampRef.current) {
        chart.data.datasets[0].pointRadius = 5;
        chart.data.datasets[0].pointHoverRadius = 10;
        chart.data.datasets[1].pointRadius = 6;
        chart.data.datasets[1].pointHoverRadius = 10;

        const labels = values.map(item => {
          const localDate = new Date(new Date(item.timestamp).getTime() + 3 * 60 * 60 * 1000);
          return localDate.toLocaleTimeString('tr-TR', { hour12: false });
        });
        const data = values.map(item => item.value);
        const outlierTimestamps = new Set(outliersRaw.map(o => o.timestamp));
        const outlierPoints = values.map(item =>
          outlierTimestamps.has(item.timestamp) ? item.value : null
        );

        chart.data.labels = labels;
        chart.data.datasets[0].data = data;
        chart.data.datasets[1].data = outlierPoints;
        chart.update();
        lastTimestampRef.current = values.length > 0
          ? new Date(values[values.length - 1].timestamp).getTime()
          : null;

        setOutliers(outliersRaw.slice(-25));
        return;
      }

      // Sliding window normal akışı
      let newPoint;
      if (manualTrigger) {
        newPoint = [...values].reverse().find(v => {
          const ts = new Date(v.timestamp).getTime();
          return ts > lastTimestampRef.current;
        });
      } else {
        const now = Date.now();
        const expectedTime = lastTimestampRef.current + refreshRate;
        newPoint = values.find(v => {
          const ts = new Date(v.timestamp).getTime();
          return ts >= expectedTime && ts <= now;
        });
      }

      if (!newPoint) return;

      const labelDate = new Date(new Date(newPoint.timestamp).getTime() + 3 * 60 * 60 * 1000);
      const label = labelDate.toLocaleTimeString('tr-TR', { hour12: false });
      const value = newPoint.value;
      const isOutlier = outliersRaw.some(o => o.timestamp === newPoint.timestamp);
      const outlierVal = isOutlier ? value : null;

      chart.data.labels.push(label);
      chart.data.datasets[0].data.push(value);
      chart.data.datasets[1].data.push(outlierVal);
      chart.update();

      setTimeout(() => {
        if (chart.data.labels.length > 25) {
          chart.data.labels.shift();
          chart.data.datasets[0].data.shift();
          chart.data.datasets[1].data.shift();
          chart.update();
        }
      }, 60);

      lastTimestampRef.current = new Date(newPoint.timestamp).getTime();

      if (isOutlier) {
        const matchedOutlier = outliersRaw.find(o => o.timestamp === newPoint.timestamp);
        if (matchedOutlier) {
          setOutliers(prev => {
            const updated = [matchedOutlier, ...prev];
            return updated.slice(0, 25);
          });
        }
      }

    } catch (err) {
      console.error('Veri alınamadı:', err);
    } finally {
      isFetchingRef.current = false;
    }
  };

  return (
    <div className="sensor-chart">
      <div className="filter-wrapper">
        <button onClick={() => setFilterOpen(prev => !prev)} className="filter-toggle">
          {filterOpen ? "Hide Filters" : "Show Filters"}
        </button>
          

        {filterOpen && (
          <div className="filter-panel">
            <div className="filter-group">
              <label>Start Date</label>
              <input type="datetime-local" value={startDate} onChange={e => setStartDate(e.target.value)} />
            </div>
            <div className="filter-group">
              <label>End Date</label>
              <input type="datetime-local" value={endDate} onChange={e => setEndDate(e.target.value)} />
            </div>
            <div className="filter-group">
              <label>Min Value</label>
              <input type="number" value={minValue} onChange={e => setMinValue(e.target.value)} />
            </div>
            <div className="filter-group">
              <label>Max Value</label>
              <input type="number" value={maxValue} onChange={e => setMaxValue(e.target.value)} />
            </div>
            <div className="filter-group">
              <label>Sampling Interval</label>
              <select value={samplingInterval} onChange={e => setSamplingInterval(e.target.value)}>
                <option value="2">2 sec</option>
                <option value="10">10 sec</option>
                <option value="30">30 sec</option>
                <option value="60">1 min</option>
                <option value="180">3 min</option>
                <option value="300">5 min</option>
                <option value="600">10 min</option>
                <option value="1800">30 min</option>
                <option value="3600">1 hour</option>
                <option value="10800">3 hours</option>
                <option value="18000">5 hours</option>
              </select>
            </div>

            <div className="filter-buttons">
              <button onClick={handleApplyFilter} className="apply-filter">Apply Filters</button>
              <button onClick={handleClearFilter} className="clear-filter">Clear Filters</button>
            </div>
          </div>
        )}
      </div>
      
      

      <canvas ref={chartRef}></canvas>
      {sensor.toLowerCase().startsWith('light') && chartInstance && <LightStats chart={chartInstance} />}
      <OutlierList sensor={sensor} outliers={outliers} />
    </div>
  );
}

function LightStats({ chart }) {
  const data = chart?.data?.datasets?.[0]?.data || [];
  if (data.length < 10) return null;

  const last10 = data.slice(-10);
  const mean = last10.reduce((a, b) => a + b, 0) / last10.length;
  const std = Math.sqrt(last10.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / last10.length);

  return (
    <div style={{ marginTop: '1rem', fontWeight: 'bold', color: '#333' }}>
      <h3>Light Statistics (Last 10 Data)</h3>
      <p>Mean: {mean.toFixed(3)}</p>
      <p>Standard Deviation: {std.toFixed(3)}</p>
    </div>
  );
}

export default SensorChart;

