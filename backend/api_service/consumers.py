import json
import math
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.gis.geos import Point
from django.core.cache import cache
from django.utils import timezone
from .models import TaiXe, NhatKyGps, NguoiDung


LIVE_GPS_CACHE_PREFIX = 'gps_live:'
LAST_PERSIST_CACHE_PREFIX = 'gps_last_persist:'
PERSIST_INTERVAL_SECONDS = 12
PERSIST_DISTANCE_METERS = 10


def _haversine_meters(lat1, lng1, lat2, lng2):
    r = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def _normalize_timestamp_seconds(timestamp_value):
    try:
        timestamp_float = float(timestamp_value)
        return timestamp_float / 1000.0 if timestamp_float > 1_000_000_000_000 else timestamp_float
    except:
        return timezone.now().timestamp()


class GpsConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.group_name = 'gps_tracking_group'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        print(f"[GPS WS] Connected: {self.channel_name}")

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)

            if data.get('type') != 'update_location':
                return

            lat = data.get('lat')
            lng = data.get('lng')
            tai_xe_id = data.get('tai_xe_id')
            ts = data.get('time') or timezone.now().timestamp()

            if None in [lat, lng, tai_xe_id]:
                return

            await self.channel_layer.group_send(
                self.group_name,
                {
                    'type': 'gps_update_event',
                    'tai_xe_id': tai_xe_id,
                    'lat': lat,
                    'lng': lng,
                    'timestamp': ts,
                }
            )

            ts_norm = _normalize_timestamp_seconds(ts)
            if self._should_persist_gps(tai_xe_id, float(lat), float(lng), ts_norm):
                await self.persist_driver_gps(tai_xe_id, float(lat), float(lng), ts_norm)

        except Exception as e:
            print(f"[GPS WS] Error in receive: {str(e)}")

    async def gps_update_event(self, event):
        await self.send(text_data=json.dumps({
            'type': 'gps_update',
            'tai_xe_id': event['tai_xe_id'],
            'lat': event['lat'],
            'lng': event['lng'],
            'timestamp': event['timestamp']
        }))

    def _should_persist_gps(self, tai_xe_id, lat, lng, ts):
        cache_key = f"{LAST_PERSIST_CACHE_PREFIX}{tai_xe_id}"
        last = cache.get(cache_key)

        if not last:
            print(f"[GPS] Driver {tai_xe_id}: First point -> Persisting...")
            return True

        elapsed = ts - float(last.get('timestamp', 0))
        moved = _haversine_meters(float(last.get('lat', 0)), float(last.get('lng', 0)), lat, lng)

        print(f"[GPS DEBUG] Driver {tai_xe_id}: {elapsed:.1f}s, {moved:.1f}m")

        if elapsed >= PERSIST_INTERVAL_SECONDS or moved >= PERSIST_DISTANCE_METERS:
            return True

        return False

    @database_sync_to_async
    def persist_driver_gps(self, tai_xe_id, lat, lng, ts):
        try:
            driver = None
            try:
                driver = TaiXe.objects.get(id=tai_xe_id)
            except TaiXe.DoesNotExist:
                user = NguoiDung.objects.get(id=tai_xe_id)
                if hasattr(user, 'tai_xe_profile'):
                    driver = user.tai_xe_profile

            if not driver:
                print(f"[GPS DB] ERROR: Không tìm thấy tài xế cho ID {tai_xe_id}")
                return

            point = Point(lng, lat, srid=4326)

            driver.toa_do_hien_tai = point
            driver.save(update_fields=['toa_do_hien_tai'])

            NhatKyGps.objects.create(tai_xe=driver, toa_do=point)

            cache.set(f"{LAST_PERSIST_CACHE_PREFIX}{tai_xe_id}", {
                'lat': lat, 'lng': lng, 'timestamp': ts
            }, timeout=3600)

            print(f"[GPS DB] SUCCESS: Đã lưu tọa độ cho Tài xế {driver.id}")

        except Exception as e:
            print(f"[GPS DB] CRITICAL ERROR: {str(e)}")
