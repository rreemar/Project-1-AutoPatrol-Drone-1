import asyncio
from mavsdk import System
from mavsdk.mission import MissionItem, MissionPlan


async def wait_for_mission_finished(drone):
    """Wait until the mission is finished."""
    async for is_finished in drone.mission.mission_progress():
        print(f"Mission progress: {is_finished.current}/{is_finished.total}")
        if is_finished.current == is_finished.total and is_finished.total > 0:
            return


async def main():
    drone = System()

    print("Connecting to drone...")
    await drone.connect(system_address="udp://:14540")

    # Wait for connection
    print("Waiting for drone to connect...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("Drone connected!")
            break

    # Wait for global position estimate  انتظار GPS   وعند اوك يتاكد ان جي بي اس جاهز ونقطة المنزل تم تسجيلها
    print("Waiting for global position estimate...")
    async for health in drone.telemetry.health():
        if health.is_global_position_ok and health.is_home_position_ok:
            print("Global position OK")
            break

    print("Arming drone...")
    await drone.action.arm()

    print("Taking off...")
    await drone.action.takeoff()
    await asyncio.sleep(8)  # الانتظار 

    home = await anext(drone.telemetry.home()) # يحصل على موقع الاقلاع
    absolute_latitude = home.latitude_deg
    absolute_longitude = home.longitude_deg

    flying_alt = 5.0
    patrol_loops = 3

    print(f"Home position: {absolute_latitude}, {absolute_longitude}")
    print(f"Flight altitude: {flying_alt}m")

    mission_items = [
        MissionItem(
            absolute_latitude + 10 * 1e-5,
            absolute_longitude,
            flying_alt, 5.0, True,
            float('nan'), float('nan'),
            MissionItem.CameraAction.NONE,
            float('nan'), float('nan'), float('nan'), float('nan'), float('nan'),
            MissionItem.VehicleAction.NONE
        ),
        MissionItem(
            absolute_latitude + 10 * 1e-5,
            absolute_longitude + 10 * 1e-5,
            flying_alt, 5.0, True,
            float('nan'), float('nan'),
            MissionItem.CameraAction.NONE,
            float('nan'), float('nan'), float('nan'), float('nan'), float('nan'),
            MissionItem.VehicleAction.NONE
        ),
        MissionItem(
            absolute_latitude,
            absolute_longitude + 10 * 1e-5,
            flying_alt, 5.0, True,
            float('nan'), float('nan'),
            MissionItem.CameraAction.NONE,
            float('nan'), float('nan'), float('nan'), float('nan'), float('nan'),
            MissionItem.VehicleAction.NONE
        ),
        MissionItem(
            absolute_latitude,
            absolute_longitude,
            flying_alt, 5.0, True,
            float('nan'), float('nan'),
            MissionItem.CameraAction.NONE,
            float('nan'), float('nan'), float('nan'), float('nan'), float('nan'),
            MissionItem.VehicleAction.NONE
        )
    ]

    mission_plan = MissionPlan(mission_items) # انشاء المهمه

    for loop in range(patrol_loops):
        print(f"\n{'='*40}")
        print(f"Starting patrol loop {loop + 1}/{patrol_loops}")
        print(f"{'='*40}")

        # يحذف المهمه القديمه 
        print("Clearing previous mission...")
        await drone.mission.clear_mission()
        await asyncio.sleep(1)

        # يرفع المهمه الجديده
        print("Uploading mission...")
        await drone.mission.upload_mission(mission_plan)
        await asyncio.sleep(2)

        # Start mission
        print("Starting mission...")
        await drone.mission.start_mission()

        # راح ينتظر الانتهاء ويبي يعطي المهمه 120 ثانيه اذا علقت او ماوصلت راح يطلع من الحلقه
        try:
            await asyncio.wait_for(wait_for_mission_finished(drone), timeout=120)
            print(f"Patrol loop {loop + 1} completed!")
        except asyncio.TimeoutError:
            print(f"Patrol loop {loop + 1} timed out!")
            break

        await asyncio.sleep(2)

    print("\nLanding...")
    await drone.action.land()

    # هنا راح ينتظر ملامستها الارض او يراقب حالة الطائره
    async for in_air in drone.telemetry.in_air():
        if not in_air:
            print("Landed!")
            break

    print("Mission completed successfully")


asyncio.run(main())
