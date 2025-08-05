import { useState, useEffect } from 'react';
import axios from 'axios';
import Sidebar from './components/Sidebar';
import SensorChart from './components/SensorChart';
import './App.css';

function App() {
  const [sensorList, setSensorList] = useState({});
  const [selectedSensor, setSelectedSensor] = useState(null);
  const [refreshRate, setRefreshRate] = useState(2000);
  const [triggerUpdate, setTriggerUpdate] = useState(0);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  // ✅ Sensör listesini güncelleyen fonksiyon
  const fetchSensors = async () => {
    try {
      const res = await axios.get('http://localhost:5000/sensors/full');
      const sensorObj = res.data;
      const ids = Object.keys(sensorObj);
      setSensorList(sensorObj);

      // Eğer mevcut seçili sensör silindiyse başka bir tanesine geç
      if (ids.length > 0 && (!selectedSensor || !sensorObj[selectedSensor])) {
        setSelectedSensor(ids[0]);
      } else if (ids.length === 0) {
        setSelectedSensor(null);
      }
    } catch (err) {
      console.error("Sensor listesi alınamadı:", err);
    }
  };

  // İlk açılışta sensörleri getir
  useEffect(() => {
    fetchSensors();
  }, []);

  // Otomatik güncelleme zamanlayıcısı
  useEffect(() => {
    const interval = setInterval(() => {
      setTriggerUpdate(prev => prev + 1);
    }, refreshRate);
    return () => clearInterval(interval);
  }, [refreshRate]);

  // ✅ Hem register hem delete sonrası çalışır
  const handleRegisterSensor = () => {
    fetchSensors();
  };

  return (
    <div className="app">
      <button className="toggle-sidebar-btn" onClick={() => setSidebarOpen(prev => !prev)}>
        {sidebarOpen ? 'Hide' : 'Hide'} Menu
      </button>
      <div className={`sidebar ${sidebarOpen ? '' : 'hidden'}`}>
        <Sidebar
          sensors={sensorList}
          onSelect={setSelectedSensor}
          selected={selectedSensor}
          onRegister={handleRegisterSensor} // Kayıt + silme sonrası çağrılır
        />
      </div>
      <main className="main-content">
        <div className="header-bar">
          <h1>{selectedSensor?.toUpperCase()} Sensor Dashboard</h1>
          <div className="controls">
            <button onClick={() => setTriggerUpdate(prev => prev + 1)} className='update-btn'>Update</button>
            <select value={refreshRate} onChange={e => setRefreshRate(Number(e.target.value))}>
              <option value={2000}>2s</option>
              <option value={6000}>6s</option>
              <option value={10000}>10s</option>
              <option value={20000}>20s</option>
              <option value={60000}>1min</option>
              <option value={180000}>3min</option>
              <option value={300000}>5min</option>
            </select>
          </div>
        </div>
        {selectedSensor && (
          <SensorChart
            sensor={selectedSensor}
            triggerUpdate={triggerUpdate}
            refreshRate={refreshRate}
          />
        )}
      </main>
    </div>
  );
}

export default App;
