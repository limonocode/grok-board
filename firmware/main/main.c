#include <stdio.h>
#include "esp_log.h"
#include "board_config.h"
#include "emotion_map.h"

static const char *TAG = "grok_board";

void app_main(void)
{
    ESP_LOGI(TAG, "grok-board pre-alpha, board %s, display %dx%d", BOARD_NAME, DISPLAY_WIDTH, DISPLAY_HEIGHT);
    ESP_LOGI(TAG, "face for 'joy' -> %s", gb_face_for_mood("joy"));
    /* M3: audio front-end, WSS session, Opus. M4: CRT UI. See docs/ROADMAP.md */
}
