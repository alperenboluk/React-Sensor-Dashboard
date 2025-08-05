const thresholds = {
    humidity: "Humidity values below 20% or above 80% are considered unhealthy for humans and can damage materials.",
    light: "Light values that significantly deviate from the recent average indicate abnormal conditions (e.g., sudden darkness or intense brightness).",
    temperature: "Temperatures below 0°C or above 50°C are considered unsafe for human comfort and can cause heat/cold stress.",
    pressure: "Pressure values below 950 hPa or above 1050 hPa are considered abnormal atmospheric conditions.",
    co2: "CO2 values above 1000 ppm indicate poor air quality and can cause drowsiness or health issues.",
    gas: "Gas concentration above 500 ppm is considered a potential hazard for indoor environments.",
    sound: "Sound levels above 80 dB are considered noise pollution and may be harmful to human hearing.",
    vibration: "Vibration values of 2.0 or more indicate significant movement, possibly from machines or earthquakes."
  };
  
  export default thresholds;