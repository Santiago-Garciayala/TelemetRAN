package telemetran.decider.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import telemetran.decider.deciders.Decider;
import telemetran.decider.deciders.HeuristicDecider;
import telemetran.decider.deciders.MachineLearningDecider;
import telemetran.decider.deciders.ReinforcementLearningDecider;

@Configuration
public class AppConfig {

    @Bean
    public Decider createDecider() {
        return createHeuristicDecider();
    }

    @Bean
    public HeuristicDecider createHeuristicDecider() {
        return new HeuristicDecider();
    }

    @Bean
    public MachineLearningDecider createMachineLearningDecider() {
        return new MachineLearningDecider();
    }

    @Bean
    public ReinforcementLearningDecider createReinforcementLearningDecider() {
        return new ReinforcementLearningDecider();
    }
}
