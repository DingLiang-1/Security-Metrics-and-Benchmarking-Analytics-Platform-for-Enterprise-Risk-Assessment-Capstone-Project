import { Flex, Spin, Typography, Space, Tooltip } from "antd";
import { ClockCircleOutlined, SyncOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import { useCalculationStatus } from "@/features/calculation-status/hooks/useCalculationStatus"
import { useEffect, useRef, useState } from 'react';

const { Text } = Typography;


export default function CalculationStatus({ component, setFetchNewCalculation}) {
    const { calculationStatus, getCalculationStatus } = useCalculationStatus(component)
    const [flagFetchNewCalculation, setFlagFetchNewCalculation] = useState(false);
    const intervalRef = useRef(null);
    const { is_calculating, last_calculated } = calculationStatus;

    // trigger initial fetch and fetch every 1 minutes
    useEffect(() => {
        getCalculationStatus();
        intervalRef.current = setInterval(getCalculationStatus, 5 * 1000);
        return () => {
            if (intervalRef.current) clearInterval(intervalRef.current);
        };
    }, [component]);

    useEffect(() => {
        if (is_calculating && flagFetchNewCalculation) {
            return;
        } else if (is_calculating) {
            setFlagFetchNewCalculation(true);
        } else if (flagFetchNewCalculation) {
            setFetchNewCalculation((prev)=>(!prev));
            setFlagFetchNewCalculation(false);
        } else {
            return;
        }
    }, [is_calculating]);

    return (
        <Flex
            vertical
            align="flex-start"
            justify="flex-start"
            gap= "1px"
        >
            {
                is_calculating ? (
                    <>
                        <Spin indicator={<SyncOutlined spin />} size="small" />
                        <Text type="warning">Calculating new results...</Text>
                    </>
                ) : (
                    <>
                        {last_calculated ? (
                            <>
                                <Text type="success">Up to date</Text>
                                <Tooltip title="Latest calculation time">
                                    <Text type="secondary">
                                        <ClockCircleOutlined style={{ marginRight: 4 }} />
                                        {dayjs(last_calculated).format("YYYY-MM-DD HH:mm")}
                                    </Text>
                                </Tooltip>
                            </>
                        ) : (
                            <>
                                <Text type="danger">No Data Available</Text>
                                <Tooltip title="Please upload data">
                                    <Text type="secondary">
                                        <ClockCircleOutlined style={{ marginRight: 3 }} />
                                        Please upload data
                                    </Text>
                                </Tooltip>
                            </>
                        )}
                    </>
                )
            }
        </Flex>
    );
};
