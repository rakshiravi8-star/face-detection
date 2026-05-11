import os
import shutil
from datetime import datetime
from config import Config
from models import get_db

ALERT_FOLDER = Config.ALERT_FOLDER


def log_visit(name, status, image_path, face_image_path=None):
    """
    Save visitor log and image if denied.
    
    Args:
        name: Visitor name or 'Unknown'/'Masked Visitor'
        status: 'Granted' or 'Denied'
        image_path: Full path to uploaded image
        face_image_path: Unused (kept for compatibility)
    """
    try:
        db = get_db()
        visitors = db.visitors
        timestamp = datetime.utcnow()
        image_filename = None
        
        print(f"\nLOG_VISIT: {name} - {status}")
        print(f"  Input image_path: {image_path}")
        print(f"  Image exists: {os.path.exists(image_path)}")
        
        # Save image only for DENIED entries
        if status == 'Denied':
            print(f"  Creating alert image...")
            os.makedirs(ALERT_FOLDER, exist_ok=True)
            
            # Create descriptive filename
            name_clean = name.replace(' ', '_')[:20]
            time_str = timestamp.strftime("%Y%m%d_%H%M%S")
            image_filename = f"alert_{name_clean}_{time_str}.jpg"
            
            dest_path = os.path.join(ALERT_FOLDER, image_filename)
            print(f"  Destination: {dest_path}")
            
            try:
                # Copy image from uploads to alerts folder
                if os.path.exists(image_path):
                    shutil.copy(image_path, dest_path)
                    
                    # Verify save was successful
                    if os.path.exists(dest_path):
                        file_size = os.path.getsize(dest_path)
                        print(f"  ✓ Saved successfully: {image_filename} ({file_size} bytes)")
                    else:
                        print(f"  ✗ FAILED: File not found after copy")
                        image_filename = None
                else:
                    print(f"  ✗ Source not found: {image_path}")
                    image_filename = None
            except Exception as e:
                print(f"  ✗ Error saving: {e}")
                image_filename = None
        else:
            print(f"  Status is {status} - no image saved")
        
        # Save to MongoDB
        record = {
            'name': name,
            'time': timestamp,
            'status': status,
            'alert': status == 'Denied',
            'image_filename': image_filename  # Store ONLY filename, not full path
        }
        
        result = visitors.insert_one(record)
        print(f"  ✓ Saved to DB with ID: {result.inserted_id}")
        if image_filename:
            print(f"  Image stored: {image_filename}")
        print()
        
        return result.inserted_id
        
    except Exception as e:
        print(f"  ✗ Database error: {e}")
        import traceback
        traceback.print_exc()
        print()
        return None
