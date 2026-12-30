import io.github.kituin.ChatImageCode.ChatImageConfig;
import io.github.kituin.chatimage.settings.SliderSetting;

import static io.github.kituin.chatimage.settings.SliderSetting.*;

public final class SliderSettingCheck {
    private static final int GUI_WIDTH = 321;
    private static final int GUI_HEIGHT = 179;

    private static final class Config extends ChatImageConfig {
        int writes;

        @Override
        public void save() {
            writes++;
        }
    }

    private static void checkRange(SliderSetting setting, int minimum, int maximum) {
        Config config = new Config();
        assert setting.min == minimum;
        for (int value = minimum; value <= maximum; value++) {
            int before = config.writes;
            boolean changed = value != setting.get(config);
            double position = (value - minimum) / (double) (maximum - minimum);
            assert setting.apply(config, position, GUI_WIDTH, GUI_HEIGHT) == value : setting;
            assert setting.get(config) == value : setting;
            assert config.writes == before + (changed ? 1 : 0) : setting;

            int writes = config.writes;
            double reopened = setting.initialValue(config, GUI_WIDTH, GUI_HEIGHT);
            assert Math.abs(reopened - position) < 1e-12 : setting;
            assert setting.apply(config, reopened, GUI_WIDTH, GUI_HEIGHT) == value : setting;
            assert config.writes == writes : "Reopening or reapplying saved " + setting;
        }
        int writes = config.writes;
        assert setting.apply(config, 1.1, GUI_WIDTH, GUI_HEIGHT) == maximum;
        assert config.writes == writes;
        assert setting.apply(config, -0.1, GUI_WIDTH, GUI_HEIGHT) == minimum;
        assert setting.apply(config, 0.0, GUI_WIDTH, GUI_HEIGHT) == minimum;
        assert config.writes == writes + 1;
    }

    public static void main(String[] args) {
        checkRange(GIF, 2, 80);
        Config rates = new Config();
        assert GIF.displayValue(rates).equals("1.00×");
        GIF.apply(rates, (2.0 - 0.1) / 3.9, GUI_WIDTH, GUI_HEIGHT);
        assert rates.gifRate == 2.0 && GIF.displayValue(rates).equals("2.00×");
        rates.gifRate = 4.0 / 7;
        GIF.apply(rates, GIF.initialValue(rates, GUI_WIDTH, GUI_HEIGHT), GUI_WIDTH, GUI_HEIGHT);
        assert rates.gifRate == 4.0 / 7 && GIF.displayValue(rates).equals("0.57×");
        assert rates.writes == 1;
        checkRange(TIMEOUT, 3, 60);
        checkRange(FILE_SIZE, 1, 16);
        checkRange(LEFT, 0, 160);
        checkRange(RIGHT, 0, 160);
        checkRange(TOP, 0, 89);
        checkRange(BOTTOM, 0, 89);
        checkRange(WIDTH, 1, GUI_WIDTH);
        checkRange(HEIGHT, 1, GUI_HEIGHT);

        // Shrinking the window clamps the knob, without rewriting a larger saved limit.
        Config config = new Config();
        config.limitWidth = 1500;
        config.gifRate = 0.1;
        assert WIDTH.initialValue(config, GUI_WIDTH, GUI_HEIGHT) == 1.0;
        assert GIF.initialValue(config, GUI_WIDTH, GUI_HEIGHT) == 0.0;
        assert WIDTH.initialValue(config, 1, 1) == 0.0;
        assert HEIGHT.initialValue(config, 0, 0) == 0.0;
        assert LEFT.initialValue(config, 1, 1) == 0.0;
        assert config.limitWidth == 1500 && config.gifRate == 0.1 && config.writes == 0;
        assert WIDTH.apply(config, 1.0, 1, 1) == 1;
        assert LEFT.apply(config, 1.0, 1, 1) == 0;
        assert config.limitWidth == 1 && config.paddingLeft == 0 && config.writes == 2;
        assert HEIGHT.apply(config, 0.5, 10, 10) == 6;
        assert HEIGHT.apply(config, 0.51, 10, 10) == 6;
        assert config.limitHeight == 6 && config.writes == 3;
    }
}
