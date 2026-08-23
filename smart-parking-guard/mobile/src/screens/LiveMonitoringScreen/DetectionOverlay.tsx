import React from 'react';
import Svg, { Rect, Text as SvgText } from 'react-native-svg';
import { colors } from '@theme/index';
import { Detection } from '@types/detection';

interface DetectionOverlayProps {
  detection: Detection | null;
  width: number;
  height: number;
}

/**
 * Renders AI analysis overlay (vehicle box, plate box) on top of the camera frame.
 * Coordinates from the backend are normalized (0..1) relative to the source frame.
 */
export const DetectionOverlay: React.FC<DetectionOverlayProps> = ({ detection, width, height }) => {
  if (!detection) return null;

  const vehicleBox = detection.boundingBox?.vehicle;
  const plateBox = detection.boundingBox?.plate;

  return (
    <Svg width={width} height={height} style={{ position: 'absolute', top: 0, left: 0 }}>
      {vehicleBox && (
        <>
          <Rect
            x={vehicleBox.x * width}
            y={vehicleBox.y * height}
            width={vehicleBox.width * width}
            height={vehicleBox.height * height}
            fill="none"
            stroke={colors.boxVehicle}
            strokeWidth={2.5}
            rx={4}
          />
          <SvgText
            x={vehicleBox.x * width}
            y={Math.max(12, vehicleBox.y * height - 6)}
            fill={colors.boxVehicle}
            fontSize={11}
            fontWeight="bold"
          >
            VEHICLE {Math.round(detection.vehicleConfidence * 100)}%
          </SvgText>
        </>
      )}

      {plateBox && (
        <>
          <Rect
            x={plateBox.x * width}
            y={plateBox.y * height}
            width={plateBox.width * width}
            height={plateBox.height * height}
            fill="none"
            stroke={colors.boxPlate}
            strokeWidth={2}
            rx={2}
          />
          <SvgText
            x={plateBox.x * width}
            y={plateBox.y * height + plateBox.height * height + 14}
            fill={colors.boxPlate}
            fontSize={11}
            fontWeight="bold"
          >
            {detection.plateNumber}
          </SvgText>
        </>
      )}
    </Svg>
  );
};
