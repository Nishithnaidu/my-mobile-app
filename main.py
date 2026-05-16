import kivy
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.garden.mapview import MapView, MapMarker
import requests
import json
from geopy.geocoders import Nominatim
from geopy.distance import geodesic

# Set window size for mobile
Window.size = (400, 800)

class GasStationApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.gas_stations = []
        self.user_location = None
        self.map_view = None

    def build(self):
        self.title = "Nearby Gas Stations"
        
        # Main layout
        main_layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        # Title
        title_label = Label(
            text='Nearby Gas Stations',
            size_hint_y=0.1,
            bold=True,
            font_size='20sp'
        )
        main_layout.add_widget(title_label)
        
        # Find stations button
        find_button = Button(
            text='Find Nearby Gas Stations',
            size_hint_y=0.1,
            background_color=(0.2, 0.6, 0.8, 1)
        )
        find_button.bind(on_press=self.find_gas_stations)
        main_layout.add_widget(find_button)
        
        # Scrollable stations list
        scroll_view = ScrollView(size_hint=(1, 0.7))
        self.stations_layout = GridLayout(
            cols=1,
            spacing=10,
            size_hint_y=None,
            padding=10
        )
        self.stations_layout.bind(minimum_height=self.stations_layout.setter('height'))
        scroll_view.add_widget(self.stations_layout)
        main_layout.add_widget(scroll_view)
        
        # Status label
        self.status_label = Label(
            text='Press "Find Nearby Gas Stations" to get started',
            size_hint_y=0.1,
            color=(0.5, 0.5, 0.5, 1)
        )
        main_layout.add_widget(self.status_label)
        
        return main_layout

    def find_gas_stations(self, instance):
        """Find nearby gas stations using OpenStreetMap Nominatim API"""
        try:
            self.status_label.text = "Fetching your location..."
            
            # Get user's current location (using IP-based geolocation as fallback)
            # In a real app, you'd use GPS via Plyer library
            response = requests.get('https://ipapi.co/json/')
            location_data = response.json()
            
            latitude = location_data.get('latitude', 40.7128)
            longitude = location_data.get('longitude', -74.0060)
            
            self.user_location = (latitude, longitude)
            self.status_label.text = f"Location: {latitude:.4f}, {longitude:.4f}"
            
            # Search for gas stations using Overpass API
            self.search_gas_stations(latitude, longitude)
            
        except Exception as e:
            self.status_label.text = f"Error: {str(e)}"

    def search_gas_stations(self, latitude, longitude):
        """Search for gas stations using Overpass API"""
        try:
            self.status_label.text = "Searching for gas stations..."
            
            # Overpass API query for gas stations
            overpass_url = "http://overpass-api.de/api/interpreter"
            query = f"""
            [bbox:{latitude-0.05},{longitude-0.05},{latitude+0.05},{longitude+0.05}];
            (
              node["amenity"="fuel"];
              way["amenity"="fuel"];
              relation["amenity"="fuel"];
            );
            out center;
            """
            
            response = requests.post(overpass_url, data=query)
            data = response.json()
            
            self.gas_stations = []
            
            # Parse results
            for element in data.get('elements', []):
                if 'tags' in element and 'name' in element['tags']:
                    if 'lat' in element:
                        lat = element['lat']
                        lon = element['lon']
                    elif 'center' in element:
                        lat = element['center']['lat']
                        lon = element['center']['lon']
                    else:
                        continue
                    
                    station = {
                        'name': element['tags'].get('name', 'Gas Station'),
                        'lat': lat,
                        'lon': lon,
                        'brand': element['tags'].get('brand', 'N/A'),
                        'address': element['tags'].get('address', 'N/A')
                    }
                    
                    # Calculate distance
                    distance = geodesic(
                        (self.user_location[0], self.user_location[1]),
                        (lat, lon)
                    ).kilometers
                    station['distance'] = distance
                    
                    self.gas_stations.append(station)
            
            # Sort by distance
            self.gas_stations.sort(key=lambda x: x['distance'])
            
            # Display stations
            self.display_stations()
            
        except Exception as e:
            self.status_label.text = f"Error searching: {str(e)}"

    def display_stations(self):
        """Display gas stations in the UI"""
        self.stations_layout.clear_widgets()
        
        if not self.gas_stations:
            self.status_label.text = "No gas stations found nearby"
            return
        
        self.status_label.text = f"Found {len(self.gas_stations)} gas stations"
        
        for station in self.gas_stations[:10]:  # Show top 10
            station_button = Button(
                text=f"{station['name']}\n{station['distance']:.2f} km away\n{station['brand']}",
                size_hint_y=None,
                height=100,
                background_color=(0.2, 0.8, 0.6, 1)
            )
            station_button.bind(on_press=lambda btn, s=station: self.show_station_details(s))
            self.stations_layout.add_widget(station_button)

    def show_station_details(self, station):
        """Show detailed information about a gas station"""
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        details_text = f"""
        Name: {station['name']}
        Brand: {station['brand']}
        Distance: {station['distance']:.2f} km
        Address: {station['address']}
        Coordinates: {station['lat']:.4f}, {station['lon']:.4f}
        """
        
        content.add_widget(Label(text=details_text, size_hint_y=0.8))
        
        close_button = Button(text='Close', size_hint_y=0.2)
        content.add_widget(close_button)
        
        popup = Popup(
            title=station['name'],
            content=content,
            size_hint=(0.9, 0.6)
        )
        
        close_button.bind(on_press=popup.dismiss)
        popup.open()

if __name__ == '__main__':
    app = GasStationApp()
    app.run()
