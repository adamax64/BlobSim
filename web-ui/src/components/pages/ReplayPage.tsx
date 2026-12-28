import { useMutation } from '@tanstack/react-query';
import { CompetitionApi, EventDto, EventType } from '../../../generated';
import defaultConfig from '../../default-config';
import { PageFrame } from '../common/PageFrame';
import { useEffect, useMemo, useState, useCallback } from 'react';
import { Box, Card, CircularProgress } from '@mui/material';
import { useParams } from '@tanstack/react-router';
import { useTranslation } from 'react-i18next';
import { ReplaySprintRaceFrame } from '../replay-components/ReplaySprintRaceFrame';
import { ReplayEnduranceRaceFrame } from '../replay-components/ReplayEnduranceRaceFrame';
import { ReplayQuarteredEventFrame } from '../replay-components/ReplayQuarteredEventFrame';
import { ReplayEliminationScoringFrame } from '../replay-components/ReplayEliminationScoringFrame';
import { useNavigate } from '@tanstack/react-router';
import { useReplayState } from '../../hooks/useReplayState';
import { getLocalizedText } from '../../utils/translation-utils';

export const ReplayPage = () => {
  const { eventId } = useParams({ from: '/replay/$eventId' });
  const competitionApi = new CompetitionApi(defaultConfig);
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();

  const {
    replayTick: currentTick,
    setReplayTick: setCurrentTick,
    stageIndex,
    setStageIndex,
  } = useReplayState(Number(eventId), 0);
  const [maxTick, setMaxTick] = useState<number | undefined>();

  const {
    data: event,
    isPending: loadingEvent,
    mutate: loadEvent,
  } = useMutation<EventDto, Error, number>({
    mutationFn: (id: number) => competitionApi.getEventByIdRouteCompetitionEventIdGet({ eventId: id }),
  });

  useEffect(() => {
    if (eventId) {
      loadEvent(Number(eventId));
    }
  }, [eventId, loadEvent]);

  useEffect(() => {
    if (event) {
      if (
        event.type === EventType.QuarteredOneShotScoring ||
        event.type === EventType.QuarteredTwoShotScoring ||
        event.type === EventType.QuarteredOneShotScoringV2 ||
        event.type === EventType.QuarteredTwoShotScoringV2
      ) {
        const totalContenderData = event.contenderData.reduce(
          (sum, contenderData) => sum + contenderData.scores.length,
          0,
        );
        setMaxTick(totalContenderData);
      } else {
        const maxContenderDataLength = Math.max(
          ...event.contenderData.map((contenderData) => contenderData.scores.length),
          0,
        );
        setMaxTick(maxContenderDataLength);
      }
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
            {t('replay.no_event_data')}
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
          <ReplayQuarteredEventFrame
            event={event}
            tick={currentTick}
            maxTick={maxTick}
            setCurrentTick={setCurrentTick}
            stageIndex={stageIndex}
            setStageIndex={setStageIndex}
            onGoBack={() => navigate({ to: '/results' })}
          />
        );
      case EventType.EnduranceRace:
        return (
          <ReplayEnduranceRaceFrame
            event={event}
            tick={currentTick}
            maxTick={maxTick}
            setCurrentTick={setCurrentTick}
            stageIndex={stageIndex}
            setStageIndex={setStageIndex}
            onGoBack={() => navigate({ to: '/results' })}
          />
        );
      case EventType.SprintRace:
        return (
          <ReplaySprintRaceFrame
            event={event}
            tick={currentTick}
            maxTick={maxTick ?? 0}
            setCurrentTick={setCurrentTick}
            stageIndex={stageIndex}
            setStageIndex={setStageIndex}
            onGoBack={() => navigate({ to: '/results' })}
          />
        );
      case EventType.EliminationScoring:
        return (
          <ReplayEliminationScoringFrame
            event={event}
            tick={currentTick}
            maxTick={maxTick}
            setCurrentTick={setCurrentTick}
            stageIndex={stageIndex}
            setStageIndex={setStageIndex}
            onGoBack={() => navigate({ to: '/results' })}
          />
        );
      default:
        return <div>Unknown Event Type</div>;
    }
  }, [loadingEvent, event, currentTick, maxTick, setCurrentTick, stageIndex, setStageIndex, navigate, t]);

  const pageTitle = useMemo(
    () =>
      event
        ? t('replay.title', {
            leagueName: getLocalizedText(event.league.name, i18n.language),
            season: event.season,
            round: event.round,
          })
        : t('replay.title_short'),
    [event, i18n.language, t],
  );

  return (
    <PageFrame pageName="replay" customPageTitle={pageTitle}>
      {eventContent()}
    </PageFrame>
  );
};
