// OutlierList.jsx
import './OutlierList.css';
function OutlierList({ sensor, outliers }) {
  return (
    <div className="outlier-list">
      <h3>Outliers for {sensor.toUpperCase()}</h3>
      {outliers.length === 0 ? (
        <p>No outliers detected.</p>
      ) : (
        outliers.map((item) => (
          <div key={item.id} className="outlier-item">
            <strong>Sensor ID:</strong> {item.sensor_id} |{" "}
            <strong>ID:</strong> {item.id} |{" "}
            <strong>Value:</strong> {item.value} |{" "}
            <strong>Timestamp:</strong>{" "}
            {new Date(new Date(item.timestamp).getTime() + 3 * 60 * 60 * 1000).toLocaleString('tr-TR', { hour12: false })}
          </div>
        ))
      )}
    </div>
  );
}

export default OutlierList;
