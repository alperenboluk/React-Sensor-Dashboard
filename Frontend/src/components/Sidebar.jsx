import { useState, useEffect } from 'react';
import axios from 'axios';
import './Sidebar.css';

function Sidebar({ sensors, onSelect, selected, onRegister }) {
  const [openGroups, setOpenGroups] = useState({});
  const [registerOpen, setRegisterOpen] = useState(true);
  const [sensorType, setSensorType] = useState('');
  const [sensorName, setSensorName] = useState('');
  const [sensorId, setSensorId] = useState('');
  const [error, setError] = useState('');
  const [subscribeOpen, setSubscribeOpen] = useState(true);
  const [subscribeId, setSubscribeId] = useState('');
  const [subscribeResult, setSubscribeResult] = useState('');
  const [showAdvancedForm, setShowAdvancedForm] = useState(false);
  const [minValue, setMinValue] = useState('');
  const [maxValue, setMaxValue] = useState('');
  const [outlierMin, setOutlierMin] = useState('');
  const [outlierMax, setOutlierMax] = useState('');
  const [nameFilter, setNameFilter] = useState('');
  const [editingSensor, setEditingSensor] = useState(null);
  const [editValues, setEditValues] = useState({
    min: '',
    max: '',
    outMin: '',
    outMax: ''
  });

  useEffect(() => {
    if (subscribeResult) {
      const timer = setTimeout(() => setSubscribeResult(''), 10000);
      return () => clearTimeout(timer);
    }
  }, [subscribeResult]);

  useEffect(() => {
    if (sensorId) {
      const timer = setTimeout(() => setSensorId(''), 10000);
      return () => clearTimeout(timer);
    }
  }, [sensorId]);

  const filteredSensors = Object.entries(sensors).filter(([id, info]) =>
    info.name.toLowerCase().includes(nameFilter.toLowerCase())
  );

  const groupedSensors = filteredSensors.reduce((groups, [sensorId, info]) => {
    const type = info.type;
    if (!groups[type]) groups[type] = [];
    groups[type].push({ sensorId, name: info.name });
    return groups;
  }, {});


  const toggleGroup = (type) => {
    setOpenGroups((prev) => ({ [type]: !prev[type] }));
  };

  const toggleRegister = () => {
    setRegisterOpen((prev) => !prev);
  };

  const handleRegister = async () => {
    if (!sensorType || !sensorName) {
      setError('All fields are required.');
      return;
    }
    try {
      const res = await axios.post('http://localhost:5000/register', {
        sensor_type: sensorType.toLowerCase(),
        sensor_name: sensorName.toLowerCase()
      });
      setSensorId(res.data.sensor_id);
      setError('');
      setSensorType('');
      setSensorName('');
      if (onRegister) onRegister();
    } catch (e) {
      if (e.response && e.response.data && e.response.data.detail === 'new_type') {
        setShowAdvancedForm(true);
      } else {
        setError('Registration failed.');
      }
    }
  };

  const handleDelete = async (sensorId) => {
    const confirmDelete = window.confirm(`Are you sure you want to delete ${sensorId.toUpperCase()}?`);
    if (!confirmDelete) return;

    try {
      await axios.post("http://localhost:5000/delete", { sensor: sensorId });
      setSensorId('');
      if (onRegister) onRegister();
    } catch {
      setError(`${sensorId.toUpperCase()} not deleted.`);
    }
  };

  const handleAdvancedRegister = async () => {
    if (minValue === '' || maxValue === '') {
      setError('Maximum and minimum values ​​are required for the new type.');
      return;
    }
    try {
      const res = await axios.post('http://localhost:5000/register', {
        sensor_type: sensorType.toLowerCase(),
        sensor_name: sensorName.toLowerCase(),
        min_value: parseFloat(minValue),
        max_value: parseFloat(maxValue),
        outlier_min: parseFloat(outlierMin),
        outlier_max: parseFloat(outlierMax),
      });
      setSensorId(res.data.sensor_id);
      setShowAdvancedForm(false);
      setError('');
      setSensorType('');
      setSensorName('');
      setMinValue('');
      setMaxValue('');
      setOutlierMin('');
      setOutlierMax('');
      if (onRegister) onRegister();
    } catch (e) {
      setError('Registration failed.');
    }
  };

  const handleEdit = async () => {
    if (!editingSensor) return;
    try {
      await axios.put('http://localhost:5000/update', {
        sensor_id: editingSensor,
        min_value: parseFloat(editValues.min),
        max_value: parseFloat(editValues.max),
        outlier_min: parseFloat(editValues.outMin),
        outlier_max: parseFloat(editValues.outMax)
      });
      setEditingSensor(null);
      if (onRegister) onRegister();
    } catch (e) {
      setError('Settings could not be updated.');
    }
  };

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <img src="/venit.png" alt="Venit Logo" />
      </div>
      <h2>SENSORS</h2>

      <div className="sidebar-content">
        <input
          type="text"
          placeholder="Filter by microprocessor..."
          value={nameFilter}
          onChange={(e) => setNameFilter(e.target.value)}
          style={{
            width: '102%',
            marginBottom: '1rem',
            padding: '6px',
            borderRadius: '4px',
            border: '1px solid #ccc'
          }}
        />

        <ul className="sensor-groups">
          {Object.entries(groupedSensors).map(([type, sensorIds]) => (
            <li key={type} className="sensor-group">
              <div className="group-header" onClick={() => toggleGroup(type)}>
                {type.toUpperCase()}
              </div>
              {openGroups[type] && (
                <ul className="sensor-list">
                  {sensorIds.map(({ sensorId, name }) => (
                    <li
                      key={sensorId}
                      className={selected === sensorId ? 'active' : ''}
                      onClick={() => onSelect(sensorId)}
                    >
                      <div className="icon-column">
                        <span
                          className="delete-icon"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleDelete(sensorId);
                          }}
                          title="Delete"
                        >
                          ⓧ
                        </span>
                        <span
                          className="settings-icon"
                          onClick={(e) => {
                            e.stopPropagation();

                            const fetchEditValues = async () => {
                              if (editingSensor === sensorId) {
                                setEditingSensor(null);
                                return;
                              }

                              setEditingSensor(sensorId);
                              const sensorInfo = sensors[sensorId];
                              const sensorType = sensorInfo?.type;

                              try {
                                const configRes = await axios.get('http://localhost:5000/config');
                                const rulesRes = await axios.get('http://localhost:5000/rules');
                                const config = configRes.data;
                                const rules = rulesRes.data;
                                const sensorConf = config?.sensors?.[sensorType] || {};
                                const sensorRules = rules?.[sensorType] || {};

                                setEditValues({
                                  min: sensorConf.min_value ?? '',
                                  max: sensorConf.max_value ?? '',
                                  outMin: sensorRules.outlier_min ?? '',
                                  outMax: sensorRules.outlier_max ?? ''
                                });
                              } catch (err) {
                                console.error("Failed to retrieve data:", err);
                                setEditValues({ min: '', max: '', outMin: '', outMax: '' });
                              }
                            };

                            fetchEditValues();
                          }}
                          title="Edit"
                        >
                          ✎
                        </span>
                      </div>


                      {sensorId.toUpperCase()} ({name.toUpperCase()})
                    </li>
                  ))}
                </ul>
              )}
            </li>
          ))}
        </ul>

        {editingSensor && (
          <div className="sensor-register">
            <h4>Edit {editingSensor.toUpperCase()}</h4>
            <input type="number" placeholder="Min Value" value={editValues.min} onChange={e => setEditValues({ ...editValues, min: e.target.value })} />
            <input type="number" placeholder="Max Value" value={editValues.max} onChange={e => setEditValues({ ...editValues, max: e.target.value })} />
            <input type="number" placeholder="Min Normal Value" value={editValues.outMin} onChange={e => setEditValues({ ...editValues, outMin: e.target.value })} />
            <input type="number" placeholder="Max Normal Value" value={editValues.outMax} onChange={e => setEditValues({ ...editValues, outMax: e.target.value })} />
            <button onClick={handleEdit}>Update</button>
          </div>
        )}

        <div className="sensor-register-accordion">
          <div className="group-header" onClick={toggleRegister}>
            SENSOR REGISTER
          </div>
          {registerOpen && (
            <div className="sensor-register">
              <input
                type="text"
                placeholder="Sensor Type (ex: humidity)"
                value={sensorType}
                onChange={(e) => setSensorType(e.target.value)}
              />
              <input
                type="text"
                placeholder="Microprocessor Name"
                value={sensorName}
                onChange={(e) => setSensorName(e.target.value)}
              />
              {!showAdvancedForm && (<button onClick={handleRegister}
                style={{ marginBottom: '0.5rem' }}>Register</button>)}
              {showAdvancedForm && (
                <>
                  <input
                    type="number"
                    placeholder="Min Value"
                    value={minValue}
                    onChange={(e) => setMinValue(e.target.value)}
                  />
                  <input
                    type="number"
                    placeholder="Max Value"
                    value={maxValue}
                    onChange={(e) => setMaxValue(e.target.value)}
                  />
                  <input
                    type="number"
                    placeholder="Min Normal Value"
                    value={outlierMin}
                    onChange={(e) => setOutlierMin(e.target.value)}
                  />
                  <input
                    type="number"
                    placeholder="Max Normal Value"
                    value={outlierMax}
                    onChange={(e) => setOutlierMax(e.target.value)}
                  />
                  <button onClick={handleAdvancedRegister}>Register</button>
                </>
              )}
              {sensorId && <p className="success-msg">ID: {sensorId}</p>}
              {error && <p className="error-msg">{error}</p>}
            </div>
          )}
        </div>

        <div className="sensor-register-accordion">
          <div className="group-header" onClick={() => setSubscribeOpen(prev => !prev)}>
            TOPIC SUBSCRIBE
          </div>
          {subscribeOpen && (
            <div className="sensor-register">
              <input
                type="text"
                placeholder="Sensor ID (örn: co2-3)"
                value={subscribeId}
                onChange={(e) => setSubscribeId(e.target.value)}
              />
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                <button
                  onClick={async () => {
                    try {
                      await axios.post("http://localhost:7000/enable", { sensor: subscribeId });
                      setSubscribeResult({ success: true, message: `Subscribed to ${subscribeId.toUpperCase()}` });
                    } catch {
                      setSubscribeResult({ success: false, message: `Sensor ${subscribeId.toUpperCase()} not found` });
                    }
                  }}
                  style={{ backgroundColor: 'green', color: 'white', flex: 1 }}
                >
                  Enable
                </button>
                <button
                  onClick={async () => {
                    try {
                      await axios.post("http://localhost:7000/disable", { sensor: subscribeId });
                      setSubscribeResult({ success: true, message: `${subscribeId.toUpperCase()} unsubscribed` });
                    } catch {
                      setSubscribeResult({ success: false, message: `Sensor ${subscribeId.toUpperCase()} not found` });
                    }
                  }}
                  style={{ backgroundColor: 'crimson', color: 'white', flex: 1 }}
                >
                  Disable
                </button>
              </div>
              {subscribeResult && (
                <p style={{ color: subscribeResult.success ? 'green' : 'red', marginTop: '0.5rem', fontSize: '0.9rem' }}>
                  {subscribeResult.message}
                </p>
              )}
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;
