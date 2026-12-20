(() => {
  const token = document.currentScript.dataset.token;
  const panel = document.querySelector('.map-panel');
  const message = panel.querySelector('.map-legend p');
  const directory = panel.querySelector('details');
  let map;
  let timer;
  function fallback() {
    clearTimeout(timer);
    panel.querySelector('#map').hidden = true;
    message.textContent = 'The interactive map is unavailable. Browse the locations below.';
    directory.open = true;
    map?.remove();
    map = null;
  }

  async function init() {
    if (!window.mapboxgl || !mapboxgl.supported()) return fallback();
    const response = await fetch('/data/locations.geojson');
    if (!response.ok) return fallback();
    const { features } = await response.json();
    const groups = new Map();
    for (const { geometry, properties } of features) {
      const key = geometry.coordinates.join(',');
      if (!groups.has(key)) groups.set(key, { coords: geometry.coordinates, people: [] });
      groups.get(key).people.push(properties);
    }
    if (!groups.size) return fallback();

    mapboxgl.accessToken = token;
    map = new mapboxgl.Map({
      container: 'map', style: 'mapbox://styles/mapbox/light-v11',
      center: [-1.8, 52.9], zoom: 5
    });
    timer = setTimeout(fallback, 15000);
    map.once('load', () => clearTimeout(timer));
    map.on('error', event => {
      if (!event.sourceId && !event.tile && map && !map.isStyleLoaded()) fallback();
    });
    map.addControl(new mapboxgl.NavigationControl({ showCompass: false }));
    for (const { coords, people } of groups.values()) {
      const marker = document.createElement('button');
      marker.className = 'map-marker';
      marker.setAttribute('aria-label', people[0].place + ', ' + people.map(p => p.person).join(', '));
      const content = document.createElement('div');
      const place = document.createElement('strong');
      place.textContent = people[0].place;
      content.append(place);
      for (const person of people) {
        const link = document.createElement('a');
        link.textContent = person.person;
        if (/^\/posts\/[a-z0-9-]+\.html$/.test(person.url)) link.href = person.url;
        content.append(document.createElement('br'), link);
      }
      const popup = new mapboxgl.Popup({ offset: 14 }).setDOMContent(content);
      new mapboxgl.Marker({ element: marker }).setLngLat(coords).setPopup(popup).addTo(map);
    }
  }
  init().catch(fallback);
})();
