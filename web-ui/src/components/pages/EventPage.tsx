import { useMutation } from '@tanstack/react-query';
import { CompetitionApi, EventDto, EventType } from '../../../generated';
import defaultConfig from '../../default-config';
import { PageFrame } from '../common/PageFrame';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Box, Card, CircularProgress } from '@mui/material';
import { QuarteredEventFrame } from '../event-components/quartered-event/QuarteredEventFrame';
import { EnduranceRaceEventFrame } from '../event-components/endurance-race/EnduranceRaceEventFrame';
import { SprintRaceEventFrame } from '../event-components/sprint-race/SprintRaceEventFrame';
import { useTranslation } from 'react-i18next';
import { EliminationScoringEventFrame } from '../event-components/elimination-scoring/EliminationScoringEventFrame';
import { getLocalizedText } from '../../utils/translation-utils';

export const EventPage = () => {
  const competitionApi = new CompetitionApi(defaultConfig);
  const { t, i18n } = useTranslation();

  const {
    data: event,
    isPending: loadingEvent,
    mutate: loadEvent,
  } = useMutation<EventDto, Error>({
    mutationFn: () => competitionApi.getCurrentEventCompetitionCurrentGet(),
  });

  useEffect(() => {
    loadEvent();
  }, []);

  const [isEventFinished, setIsEventFinished] = useState(false);
  useEffect(() => {
    if (event) {
      setIsEventFinished(event.isFinished ?? false);
    }
  }, [event]);

  const eventContent = useCallback(() => {
    if (loadingEvent) {
      return (
        <Card>
          <Box display="flex" justifyContent="center" alignItems="center" padding={4}>
            <CircularProgress size={48} />
          </Box>
        </Card>
      );
    }

    if (!event) {
      return (
        <Card>
          <Box display="flex" justifyContent="center" alignItems="center" padding={4}>
            {t('event.no_event_data')}
          </Box>
        </Card>
      );
    }

    switch (event.type) {
      case EventType.QuarteredTwoShotScoring:
      case EventType.QuarteredOneShotScoring:
      case EventType.QuarteredOneShotScoringV2:
      case EventType.QuarteredTwoShotScoringV2:
        return (
          <QuarteredEventFrame
            event={event}
            setIsEventFinished={setIsEventFinished}
            isEventFinished={isEventFinished}
          />
        );
      case EventType.EnduranceRace:
        return (
          <EnduranceRaceEventFrame
            event={event}
            setIsEventFinished={setIsEventFinished}
            isEventFinished={isEventFinished}
          />
        );
      case EventType.SprintRace:
        return (
          <SprintRaceEventFrame
            event={event}
            setIsEventFinished={setIsEventFinished}
            isEventFinished={isEventFinished}
          />
        );
      case EventType.EliminationScoring:
        return (
          <EliminationScoringEventFrame
            event={event}
            setIsEventFinished={setIsEventFinished}
            isEventFinished={isEventFinished}
          />
        );
    }
  }, [loadingEvent, event, isEventFinished, setIsEventFinished, t]);

  const pageTitle = useMemo(
    () =>
      event
        ? t('event.title', {
            leagueName: getLocalizedText(event.league.name, i18n.language),
            season: event.season,
            round: event.round,
          })
        : t('event.title_short'),
    [event, i18n.language, t],
  );

  return (
    <PageFrame pageName="event" customPageTitle={pageTitle}>
      {eventContent()}
    </PageFrame>
  );
};
