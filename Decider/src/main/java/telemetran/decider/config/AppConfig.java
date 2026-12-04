package telemetran.decider.config;

import lombok.Getter;
import lombok.Setter;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.PropertySource;
import telemetran.decider.deciders.Decider;
import telemetran.decider.deciders.HeuristicDecider;
import telemetran.decider.deciders.MachineLearningDecider;
import telemetran.decider.deciders.ReinforcementLearningDecider;

@Configuration
public class AppConfig {
    @Bean
    @ConditionalOnProperty(prefix = "decider", name = "default-decider", havingValue = "HeuristicDecider")
    public Decider createHeuristicDecider() {
        return new HeuristicDecider();
    }

    @Bean
    @ConditionalOnProperty(prefix = "decider", name = "default-decider", havingValue = "MachineLearningDecider")
    public Decider createMachineLearningDecider() {
        return new MachineLearningDecider();
    }

    @Bean
    @ConditionalOnProperty(prefix = "decider", name = "default-decider", havingValue = "ReinforcementLearningDecider")
    public Decider createReinforcementLearningDecider() {
        return new ReinforcementLearningDecider();
    }
}
