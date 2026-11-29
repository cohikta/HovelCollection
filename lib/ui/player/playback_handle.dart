import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:media_kit/media_kit.dart';
import 'package:media_kit_video/media_kit_video.dart';

import '../../core_bridge.dart';
import '../../local_store.dart';
import '../../models.dart';
import '../../playback_preferences.dart';
import '../../playback_session.dart';

Player _player() => Player(
  configuration: PlayerConfiguration(
    bufferSize: 32 * 1024 * 1024,
    logLevel: Platform.isIOS && !kReleaseMode
        ? MPVLogLevel.v
        : MPVLogLevel.error,
  ),
);

class PlaybackHandle {
  PlaybackHandle({
    required AppRepository repository,
    required LocalStore store,
    required DramaDetail detail,
    required int index,
    double position = 0,
    bool autoplay = true,
    bool preopen = true,
  }) {
    final decoder = store.playbackPreferences.televisionDecoder;
    final main = _player();
    _configuration =
        Platform.isAndroid && decoder == TelevisionDecoder.hardwareDirect
        ? const VideoControllerConfiguration(
            vo: 'mediacodec_embed',
            hwdec: 'mediacodec',
          )
        : VideoControllerConfiguration(
            enableHardwareAcceleration:
                !Platform.isIOS ||
                decoder == TelevisionDecoder.optimized ||
                decoder == TelevisionDecoder.hardwareDirect,
          );
    _videos[main] = VideoController(main, configuration: _configuration);
    session = PlaybackSession(
      repository: repository,
      store: store,
      detail: detail,
      player: main,
      preopen: preopen,
      standbyFactory: preopen ? _player : null,
      index: index,
      position: position,
      autoplay: autoplay,
    );
  }

  late final PlaybackSession session;
  late final VideoControllerConfiguration _configuration;
  final _videos = <Player, VideoController>{};

  VideoController video(Player player) => _videos.putIfAbsent(
    player,
    () => VideoController(player, configuration: _configuration),
  );

  void dispose() {
    session.dispose();
    for (final controller in _videos.values) {
      controller.dispose();
    }
    _videos.clear();
  }
}
