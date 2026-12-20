import { useEffect, useState } from "react";
import { uploadService } from "../services/upload.service.js";

export function AuthImage({ imageId, alt, className = "preview-img" }) {
  const [objectUrl, setObjectUrl] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!imageId) {
      return undefined;
    }

    let active = true;
    let createdUrl = null;

    uploadService
      .fetchAuthenticatedImageUrl(imageId)
      .then((url) => {
        if (active) {
          createdUrl = url;
          setObjectUrl(url);
          setFailed(false);
        } else {
          URL.revokeObjectURL(url);
        }
      })
      .catch(() => {
        if (active) {
          setFailed(true);
        }
      });

    return () => {
      active = false;
      if (createdUrl) {
        URL.revokeObjectURL(createdUrl);
      }
    };
  }, [imageId]);

  if (failed) {
    return (
      <div className="empty-state" style={{ padding: 16 }}>
        Image preview unavailable
      </div>
    );
  }

  if (!objectUrl) {
    return (
      <div className="empty-state" style={{ padding: 16 }}>
        Loading image...
      </div>
    );
  }

  return <img src={objectUrl} alt={alt} className={className} />;
}
