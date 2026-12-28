export type MqttTopicChannel = "telemetry" | "status" | "commands" | "ack";

export interface ParsedDeviceTopic {
  version: "v1";
  farmId: string;
  deviceIdentifier: string;
  channel: MqttTopicChannel;
}

const TOPIC_PATTERN =
  /^v1\/farms\/([A-Za-z0-9_-]+)\/devices\/([A-Za-z0-9_-]+)\/(telemetry|status|commands|ack)$/;

export function buildDeviceTopic(
  farmId: string,
  deviceIdentifier: string,
  channel: MqttTopicChannel,
): string {
  return `v1/farms/${farmId}/devices/${deviceIdentifier}/${channel}`;
}

export function parseDeviceTopic(topic: string): ParsedDeviceTopic | null {
  const match = TOPIC_PATTERN.exec(topic.trim());
  if (!match) {
    return null;
  }

  const [, farmId, deviceIdentifier, channel] = match;
  if (!farmId || !deviceIdentifier || !channel) {
    return null;
  }

  return {
    version: "v1",
    farmId,
    deviceIdentifier,
    channel: channel as MqttTopicChannel,
  };
}
